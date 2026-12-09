import os
import re
import numpy as np
import torch
import matplotlib.pyplot as plt
from torch.utils.data import DataLoader, TensorDataset
from netCDF4 import Dataset
from scipy.interpolate import griddata
from scipy.ndimage import gaussian_filter1d
from sklearn.preprocessing import MinMaxScaler


def preprocess_emit_data_Robust(
    nc_path,
    scaler_Rrs,
    use_diff=False,
    full_band_wavelengths=None,
    use_spectral_mask=True
):

    if full_band_wavelengths is None:
        raise ValueError("full_band_wavelengths must be provided to match EMIT Rrs bands")

    def find_closest_band(target, available_bands):
        rrs_bands = [b for b in available_bands if b.startswith("Rrs_")]
        available_waves = [int(b.split('_')[1]) for b in rrs_bands]
        if not available_waves:
            raise ValueError("❌ No Rrs_* bands found in dataset")
        closest_wave = min(available_waves, key=lambda w: abs(w - target))
        return f'Rrs_{closest_wave}'

    dataset = Dataset(nc_path)

    latitude = dataset.variables['lat'][:]
    longitude = dataset.variables['lon'][:]

    all_vars = dataset.variables.keys()

    # ============================
    # band selection
    # ============================
    bands_to_extract = []
    for w in full_band_wavelengths:
        band_name = f'Rrs_{int(w)}'
        if band_name in all_vars:
            bands_to_extract.append(band_name)
        else:
            closest = find_closest_band(int(w), all_vars)
            print(f"⚠️ {band_name} does not exist, using {closest}")
            bands_to_extract.append(closest)

    filtered_Rrs = np.array([dataset.variables[band][:] for band in bands_to_extract])
    filtered_Rrs = np.moveaxis(filtered_Rrs, 0, -1)

    # ============================
    # 🔥 mask（核心改动）
    # ============================
    mask_nanfree = np.all(~np.isnan(filtered_Rrs), axis=2)

    target_443 = f'Rrs_443' if 'Rrs_443' in bands_to_extract else find_closest_band(443, bands_to_extract)
    target_560 = f'Rrs_560' if 'Rrs_560' in bands_to_extract else find_closest_band(560, bands_to_extract)

    print(f"Using {target_443} and {target_560} for mask check.")

    idx_443 = bands_to_extract.index(target_443)
    idx_560 = bands_to_extract.index(target_560)

    if use_spectral_mask:
        mask_condition = filtered_Rrs[:, :, idx_443] <= filtered_Rrs[:, :, idx_560]
        mask = mask_nanfree & mask_condition
        print("✅ Spectral mask ENABLED")
    else:
        mask = mask_nanfree
        print("⚠️ Spectral mask DISABLED (only NaN)")

    print(f"Remaining pixels: {int(np.sum(mask))}")

    if not np.any(mask):
        raise ValueError("❌ No valid pixels")

    valid_test_data = filtered_Rrs[mask]

    # ============================
    # smooth + diff
    # ============================
    if use_diff:
        from scipy.ndimage import gaussian_filter1d
        Rrs_smoothed = np.array([
            gaussian_filter1d(spectrum, sigma=1)
            for spectrum in valid_test_data
        ])
        Rrs_processed = np.diff(Rrs_smoothed, axis=1)
        print("✅ [5] Performed Gaussian smoothing + first-order differencing")
    else:
        Rrs_processed = valid_test_data
        print("✅ [5] Smoothing and differencing not enabled")

    # ============================
    # normalize
    # ============================
    Rrs_normalized = scaler_Rrs.transform(
        torch.tensor(Rrs_processed, dtype=torch.float32)
    ).numpy()

    # ============================
    # DataLoader
    # ============================
    test_tensor = TensorDataset(torch.tensor(Rrs_normalized).float())
    test_loader = DataLoader(test_tensor, batch_size=2048, shuffle=False)

    print("✅ [6] DataLoader construction completed")

    return test_loader, filtered_Rrs, mask, latitude, longitude


def infer_and_visualize_single_model_EMIT_Robust(
    model, test_loader, Rrs, mask, latitude, longitude,
    save_folder, rgb_nc_file, structure_name,
    TSS_scalers_dict, vmin=0, vmax=50, exposure_coefficient=5.0, predictions_only=False
):
    device = next(model.parameters()).device
    predictions_all = []

    # === Model inference ===
    with torch.no_grad():
        for batch in test_loader:
            batch = batch[0].to(device)
            output_dict = model(batch)

            # === Inverse transform using scalers ===
            predictions_log = TSS_scalers_dict['robust'].inverse_transform(
                torch.tensor(output_dict['pred_y'].cpu().numpy(), dtype=torch.float32)
            )
            predictions_real = TSS_scalers_dict['log'].inverse_transform(
                predictions_log
            ).numpy()
            predictions_all.append(predictions_real)

    predictions_all = np.vstack(predictions_all).squeeze(-1)

    # Fill predictions into 2D array according to mask
    outputs = np.full((Rrs.shape[0], Rrs.shape[1]), np.nan)
    outputs[mask] = predictions_all

    # Save as [lat, lon, value]
    lat_flat = latitude.flatten()
    lon_flat = longitude.flatten()
    output_flat = outputs.flatten()
    final_output = np.column_stack((lat_flat, lon_flat, output_flat))
    if np.ma.isMaskedArray(final_output):
        final_output = final_output.filled(np.nan)

    os.makedirs(save_folder, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(structure_name))[0]
    npy_path = os.path.join(save_folder, f"{base_name}.npy")
    png_path = os.path.join(save_folder, f"{base_name}.png")
    np.save(npy_path, final_output)
    if predictions_only:
        return final_output

    # === Construct RGB image from EMIT L2R .nc ===
    with Dataset(rgb_nc_file) as ds:
        # Latitude
        if 'lat' in ds.variables:
            lat_var = ds.variables['lat'][:]
        elif 'latitude' in ds.variables:
            lat_var = ds.variables['latitude'][:]
        else:
            raise KeyError("Latitude variable not found")

        # Longitude
        if 'lon' in ds.variables:
            lon_var = ds.variables['lon'][:]
        elif 'longitude' in ds.variables:
            lon_var = ds.variables['longitude'][:]
        else:
            raise KeyError("Longitude variable not found")

        # rhos band list
        band_list = []
        for name in ds.variables:
            m = re.match(r'^rhos_(\d+(?:\.\d+)?)$', name)
            if m:
                wl = float(m.group(1))
                band_list.append((wl, name))
        if not band_list:
            raise ValueError("No rhos_* bands found")

        # Select nearest RGB bands
        targets = {'R': 664.0, 'G': 559.0, 'B': 492.0}
        def pick_nearest(target_nm):
            return min(band_list, key=lambda x: abs(x[0] - target_nm))[1]

        var_R = pick_nearest(targets['R'])
        var_G = pick_nearest(targets['G'])
        var_B = pick_nearest(targets['B'])

        R = ds.variables[var_R][:]
        G = ds.variables[var_G][:]
        B = ds.variables[var_B][:]

        if isinstance(R, np.ma.MaskedArray): R = R.filled(np.nan)
        if isinstance(G, np.ma.MaskedArray): G = G.filled(np.nan)
        if isinstance(B, np.ma.MaskedArray): B = B.filled(np.nan)

    # Lat/lon grid
    if lat_var.ndim == 1 and lon_var.ndim == 1:
        lat2d, lon2d = np.meshgrid(lat_var, lon_var, indexing='ij')
    else:
        lat2d, lon2d = lat_var, lon_var

    H, W = R.shape
    lat_flat = lat2d.reshape(-1)
    lon_flat = lon2d.reshape(-1)
    R_flat, G_flat, B_flat = R.reshape(-1), G.reshape(-1), B.reshape(-1)

    lat_top, lat_bot = np.nanmax(lat2d), np.nanmin(lat2d)
    lon_min, lon_max = np.nanmin(lon2d), np.nanmax(lon2d)
    grid_lat = np.linspace(lat_top, lat_bot, H)
    grid_lon = np.linspace(lon_min, lon_max, W)
    grid_lon, grid_lat = np.meshgrid(grid_lon, grid_lat)

    R_interp = griddata((lon_flat, lat_flat), R_flat, (grid_lon, grid_lat), method='linear')
    G_interp = griddata((lon_flat, lat_flat), G_flat, (grid_lon, grid_lat), method='linear')
    B_interp = griddata((lon_flat, lat_flat), B_flat, (grid_lon, grid_lat), method='linear')

    rgb_image = np.stack((R_interp, G_interp, B_interp), axis=-1)
    rgb_max = np.nanmax(rgb_image)
    if not np.isfinite(rgb_max) or rgb_max == 0:
        rgb_max = 1.0
    rgb_image = np.clip((rgb_image / rgb_max) * exposure_coefficient, 0, 1)
    extent_raw = [lon_min, lon_max, lat_bot, lat_top]

    # Interpolate predictions to same grid
    interp_output = griddata(
        (final_output[:, 1], final_output[:, 0]),  # lon, lat
        final_output[:, 2],
        (grid_lon, grid_lat),
        method='linear'
    )
    interp_output = np.ma.masked_invalid(interp_output)

    # Plot and save PNG
    plt.figure(figsize=(24, 6))
    plt.imshow(rgb_image, extent=extent_raw, origin='upper')
    im = plt.imshow(interp_output, extent=extent_raw, cmap='jet',
                    alpha=1, origin='upper', vmin=vmin, vmax=vmax)
    cbar = plt.colorbar(im)
    #cbar.set_label('(mg m$^{-3}$)', fontsize=16)
    plt.title(f"{structure_name}", loc='left', fontsize=20)
    plt.savefig(png_path, dpi=300, bbox_inches='tight', pad_inches=0.1)
    plt.show()

    print(f"✅ Saved {png_path}")
    print(f"✅ Saved {npy_path} (for npy_to_tif)")

    # Return numpy array for direct use
    return final_output


def preprocess_emit_data_minmax(
    nc_path,
    full_band_wavelengths=None,
    diff_before_norm=False,
    diff_after_norm=False,
    use_spectral_mask=True
):

    print(f"📥 Start processing: {nc_path}")

    if full_band_wavelengths is None or len(full_band_wavelengths) == 0:
        raise ValueError("full_band_wavelengths must be provided")

    full_band_wavelengths = [int(w) for w in full_band_wavelengths]

    try:
        with Dataset(nc_path) as dataset:

            latitude = dataset.variables['lat'][:]
            longitude = dataset.variables['lon'][:]

            all_vars = set(dataset.variables.keys())

            available_wavelengths = [
                float(v.split('_')[1]) for v in all_vars if v.startswith('Rrs_')
            ]

            def find_closest_band(target_nm):
                nearest = min(available_wavelengths, key=lambda w: abs(w - target_nm))
                return f"Rrs_{int(nearest)}"

            # ============================
            # band selection
            # ============================
            bands_to_extract = []
            for w in full_band_wavelengths:
                band_name = f"Rrs_{w}"
                if band_name in all_vars:
                    bands_to_extract.append(band_name)
                else:
                    closest = find_closest_band(w)
                    print(f"⚠️ {band_name} not found, using {closest}")
                    bands_to_extract.append(closest)

            seen = set()
            bands_to_extract = [b for b in bands_to_extract if not (b in seen or seen.add(b))]

            if len(bands_to_extract) == 0:
                raise ValueError("❌ No usable bands")

            # ============================
            # stack
            # ============================
            Rrs_stack = []
            for band in bands_to_extract:
                Rrs_stack.append(dataset.variables[band][:])

            Rrs = np.array(Rrs_stack)
            Rrs = np.moveaxis(Rrs, 0, -1)
            filtered_Rrs = Rrs

            # ============================
            # find 440 & 560
            # ============================
            have_waves = [int(b.split('_')[1]) for b in bands_to_extract]

            def nearest_idx(target_nm):
                nearest_w = min(have_waves, key=lambda w: abs(w - target_nm))
                return bands_to_extract.index(f"Rrs_{nearest_w}")

            idx_440 = bands_to_extract.index("Rrs_440") if "Rrs_440" in bands_to_extract else nearest_idx(440)
            idx_560 = bands_to_extract.index("Rrs_560") if "Rrs_560" in bands_to_extract else nearest_idx(560)

            print(f"✅ Mask bands: {bands_to_extract[idx_440]} & {bands_to_extract[idx_560]}")

            # ============================
            # 🔥 mask（核心）
            # ============================
            mask_nanfree = np.all(~np.isnan(filtered_Rrs), axis=2)

            if use_spectral_mask:
                mask_condition = filtered_Rrs[:, :, idx_560] >= filtered_Rrs[:, :, idx_440]
                mask = mask_nanfree & mask_condition
                print("✅ Spectral mask ENABLED")
            else:
                mask = mask_nanfree
                print("⚠️ Spectral mask DISABLED")

            print(f"Remaining pixels: {int(np.sum(mask))}")

            if not np.any(mask):
                raise ValueError("❌ No valid pixels")

            valid_test_data = filtered_Rrs[mask]

        # ============================
        # smoothing
        # ============================
        if diff_before_norm or diff_after_norm:
            from scipy.ndimage import gaussian_filter1d
            Rrs_smoothed = np.array([
                gaussian_filter1d(spectrum, sigma=1)
                for spectrum in valid_test_data
            ])
        else:
            Rrs_smoothed = valid_test_data

        # ============================
        # diff before
        # ============================
        if diff_before_norm:
            Rrs_preprocessed = np.diff(Rrs_smoothed, axis=1)
        else:
            Rrs_preprocessed = Rrs_smoothed

        # ============================
        # normalize
        # ============================
        scalers = [MinMaxScaler((1, 10)) for _ in range(Rrs_preprocessed.shape[0])]

        Rrs_normalized = np.array([
            scalers[i].fit_transform(row.reshape(-1, 1)).flatten()
            for i, row in enumerate(Rrs_preprocessed)
        ])

        # ============================
        # diff after
        # ============================
        if diff_after_norm:
            Rrs_normalized = np.diff(Rrs_normalized, axis=1)

        # ============================
        # dataloader
        # ============================
        test_tensor = TensorDataset(torch.tensor(Rrs_normalized).float())
        test_loader = DataLoader(test_tensor, batch_size=1024, shuffle=False)

        return test_loader, Rrs, mask, latitude, longitude

    except Exception as e:
        print(f"❌ ERROR: {e}")
        return None


def infer_and_visualize_single_model_EMIT_minmax(
    model, test_loader, Rrs, mask, latitude, longitude,
    save_folder, rgb_nc_file, structure_name,
    vmin=0, vmax=50, log_offset=0.01, exposure_coefficient=5.0, predictions_only=False
):
    device = next(model.parameters()).device
    predictions_all = []

    # === Model inference ===
    with torch.no_grad():
        for batch in test_loader:
            batch = batch[0].to(device)
            output_dict = model(batch)
            predictions = output_dict['pred_y']
            predictions_np = predictions.cpu().numpy()
            predictions_original = (10 ** predictions_np) - log_offset
            predictions_all.append(predictions_original)

    predictions_all = np.vstack(predictions_all).squeeze(-1)

    # Fill predictions into 2D array according to mask
    outputs = np.full((Rrs.shape[0], Rrs.shape[1]), np.nan)
    outputs[mask] = predictions_all

    # Flatten lat/lon and combine with predictions
    lat_flat = latitude.flatten()
    lon_flat = longitude.flatten()
    output_flat = outputs.flatten()
    final_output = np.column_stack((lat_flat, lon_flat, output_flat))
    if np.ma.isMaskedArray(final_output):
        final_output = final_output.filled(np.nan)

    # Save .npy file (lat, lon, value)
    os.makedirs(save_folder, exist_ok=True)
    base_name = os.path.splitext(os.path.basename(structure_name))[0]
    npy_path = os.path.join(save_folder, f"{base_name}.npy")
    png_path = os.path.join(save_folder, f"{base_name}.png")
    np.save(npy_path, final_output)
    if predictions_only:
        return final_output

    # === Read RGB bands from .nc file ===
    with Dataset(rgb_nc_file) as ds:
        if 'lat' in ds.variables:
            lat_var = ds.variables['lat'][:]
        elif 'latitude' in ds.variables:
            lat_var = ds.variables['latitude'][:]
        else:
            raise KeyError("Latitude variable not found (lat/latitude)")

        if 'lon' in ds.variables:
            lon_var = ds.variables['lon'][:]
        elif 'longitude' in ds.variables:
            lon_var = ds.variables['longitude'][:]
        else:
            raise KeyError("Longitude variable not found (lon/longitude)")

        band_list = []
        for name in ds.variables.keys():
            m = re.match(r'^rhos_(\d+(?:\.\d+)?)$', name)
            if m:
                wl = float(m.group(1))
                band_list.append((wl, name))
        if not band_list:
            raise ValueError("No rhos_* bands found in file")

        targets = {'R': 664.0, 'G': 559.0, 'B': 492.0}
        def pick_nearest(target_nm):
            idx = int(np.argmin([abs(w - target_nm) for w, _ in band_list]))
            wl_sel, name_sel = band_list[idx]
            return wl_sel, name_sel

        wl_R, var_R = pick_nearest(targets['R'])
        wl_G, var_G = pick_nearest(targets['G'])
        wl_B, var_B = pick_nearest(targets['B'])

        print(f"RGB band selection: R→{var_R} (Δ{wl_R - targets['R']:+.1f}nm), "
              f"G→{var_G} (Δ{wl_G - targets['G']:+.1f}nm), "
              f"B→{var_B} (Δ{wl_B - targets['B']:+.1f}nm)")

        R = ds.variables[var_R][:]
        G = ds.variables[var_G][:]
        B = ds.variables[var_B][:]
        if isinstance(R, np.ma.MaskedArray): R = R.filled(np.nan)
        if isinstance(G, np.ma.MaskedArray): G = G.filled(np.nan)
        if isinstance(B, np.ma.MaskedArray): B = B.filled(np.nan)

    if lat_var.ndim == 1 and lon_var.ndim == 1:
        lat2d, lon2d = np.meshgrid(np.asarray(lat_var), np.asarray(lon_var), indexing='ij')
    else:
        lat2d, lon2d = np.asarray(lat_var), np.asarray(lon_var)

    H, W = R.shape
    lat_flat = lat2d.reshape(-1)
    lon_flat = lon2d.reshape(-1)
    R_flat, G_flat, B_flat = R.reshape(-1), G.reshape(-1), B.reshape(-1)

    lat_top, lat_bot = np.nanmax(lat2d), np.nanmin(lat2d)
    lon_min, lon_max = np.nanmin(lon2d), np.nanmax(lon2d)
    grid_lat = np.linspace(lat_top, lat_bot, H)
    grid_lon = np.linspace(lon_min, lon_max, W)
    grid_lon, grid_lat = np.meshgrid(grid_lon, grid_lat)

    R_interp = griddata((lon_flat, lat_flat), R_flat, (grid_lon, grid_lat), method='linear')
    G_interp = griddata((lon_flat, lat_flat), G_flat, (grid_lon, grid_lat), method='linear')
    B_interp = griddata((lon_flat, lat_flat), B_flat, (grid_lon, grid_lat), method='linear')

    rgb_image = np.stack((R_interp, G_interp, B_interp), axis=-1)
    rgb_max = np.nanmax(rgb_image)
    if not np.isfinite(rgb_max) or rgb_max == 0:
        rgb_max = 1.0
    rgb_image = np.clip((rgb_image / rgb_max) * exposure_coefficient, 0, 1)
    extent_raw = [lon_min, lon_max, lat_bot, lat_top]

    interp_output = griddata(
        (final_output[:, 1], final_output[:, 0]),
        final_output[:, 2],
        (grid_lon, grid_lat),
        method='linear'
    )
    interp_output = np.ma.masked_invalid(interp_output)

    plt.figure(figsize=(24, 6))
    plt.imshow(rgb_image, extent=extent_raw, origin='upper')
    im = plt.imshow(interp_output, extent=extent_raw, cmap='jet',
                    alpha=1, origin='upper', vmin=vmin, vmax=vmax)
    cbar = plt.colorbar(im)
    #cbar.set_label('(mg m$^{-3}$)', fontsize=16)
    plt.title(f"{structure_name}", loc='left', fontsize=20)
    plt.savefig(png_path, dpi=300, bbox_inches='tight', pad_inches=0.1)
    plt.show()

    print(f"✅ Saved {png_path}")
    print(f"✅ Saved {npy_path} (for npy_to_tif)")

    # Return numpy array for direct use
    return final_output
