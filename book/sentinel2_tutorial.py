"""Support code for the Sentinel-2 review notebook; not a HyperCoast API."""
import hashlib
import importlib.util
import io
import os
from pathlib import Path
import pickle
import re
import subprocess
import sys
from collections import OrderedDict

import matplotlib.pyplot as plt
import numpy as np
import requests
import torch
import xarray as xr

SOURCE = "https://raw.githubusercontent.com/bingqing-liu/S2-Water-Quality/76baa0251594d284fad2160548949524573ee10e"
INFERENCE = Path(__file__).resolve().parents[1] / "sentinel2" / "inference"
sys.path.insert(0, str(INFERENCE))
from MoE_VAE import MoE_VAE
from model_inference import (
    preprocess_emit_data_Robust, preprocess_emit_data_minmax,
    infer_and_visualize_single_model_EMIT_Robust,
    infer_and_visualize_single_model_EMIT_minmax,
)
from preprocess import RobustMinMaxScaler, LogScaler

MODELS = {
    "chla": ("Chl-a", [443, 492, 560, 665, 704, 740], [128, 64, 32], [32, 64, 128], 30, "mg m-3"),
    "tss": ("TSS", [443, 492, 560, 665, 704, 740, 783, 833, 865], [128, 64, 32], [32, 64, 128], 50, "g m-3"),
    "acdom": ("aCDOM440", [443, 492, 560, 665, 704], [64, 32], [32, 64], 5, "m-1"),
}
LABELS = {
    "chla": ("Chlorophyll-a", "mg m⁻³"),
    "tss": ("Total suspended solids", "g m⁻³"),
    "acdom": ("CDOM absorption at 440 nm", "m⁻¹"),
}

def fetch_support(relative_path, cache_dir):
    """Fetch only the exact public support files used by this walkthrough."""
    digest = ASSETS[relative_path]
    destination = Path(cache_dir) / relative_path
    if destination.is_file() and hashlib.sha256(destination.read_bytes()).hexdigest() == digest:
        return destination
    response = requests.get(f"{SOURCE}/{relative_path}", timeout=(20, 120))
    response.raise_for_status()
    if hashlib.sha256(response.content).hexdigest() != digest:
        raise ValueError(f"Checksum mismatch: {relative_path}")
    destination.parent.mkdir(parents=True, exist_ok=True)
    temporary = destination.with_suffix(destination.suffix + ".part")
    temporary.write_bytes(response.content)
    temporary.replace(destination)
    return destination

def download_l1c(scene_name, folder):
    """Temporary tutorial adapter; use HyperCoast download_msi after release."""
    name = scene_name.removesuffix(".SAFE") + ".SAFE"
    if not re.fullmatch(r"S2[ABCD]_MSIL1C_\d{8}T\d{6}_N\d{4}_R\d{3}_T\d{2}[A-Z]{3}_\d{8}T\d{6}\.SAFE", name):
        raise ValueError("Enter the full Sentinel-2 Level-1C scene name.")
    folder = Path(folder)
    safe = folder / name
    if (safe / "manifest.safe").is_file():
        return safe
    response = requests.get(
        "https://catalogue.dataspace.copernicus.eu/odata/v1/Products",
        params={"$filter": f"Name eq '{name}' and Online eq true", "$select": "Id,Name", "$top": 2},
        timeout=40,
    )
    response.raise_for_status()
    products = response.json()["value"]
    if len(products) != 1 or products[0]["Name"] != name:
        raise ValueError(f"Expected one online Copernicus product named {name}.")
    plugin = fetch_support("s2_cdse.py", folder / ".support")
    spec = importlib.util.spec_from_file_location("_s2_cdse_tutorial", plugin)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.download_s2([{"id": products[0]["Id"], "name": name}], out_dir=str(folder))
    if not (safe / "manifest.safe").is_file():
        raise RuntimeError("The scene download did not produce a complete .SAFE product.")
    return safe

def correct_scene(safe, acolite_dir, output, settings):
    """Run the previously tested ACOLITE package with the displayed settings."""
    safe, output = Path(safe).resolve(), Path(output).resolve()
    acolite_dir = Path(acolite_dir).resolve()
    name = "acolite.exe" if os.name == "nt" else "acolite"
    executable = acolite_dir / "dist" / "acolite" / name
    if not executable.is_file():
        raise FileNotFoundError(f"Select the extracted ACOLITE folder: cannot find {executable}")
    output.mkdir(parents=True, exist_ok=True)
    settings_file = output / "acolite_settings.txt"
    settings_file.write_text(
        f"inputfile={safe}\noutput={output}\n" + settings.strip() + "\n", encoding="utf-8",
    )
    clean = {k: v for k, v in os.environ.items() if k not in {
        "GDAL_DRIVER_PATH", "GDAL_DATA", "GDAL_PLUGIN_PATH", "PROJ_LIB", "PROJ_DATA",
        "PROJ_NETWORK", "LD_LIBRARY_PATH", "LD_PRELOAD", "PYTHONPATH", "PYTHONHOME",
    }}
    bundled = executable.parent / "_internal"
    if os.name == "nt" and bundled.is_dir():
        paths = [part for part in clean.get("PATH", "").split(os.pathsep)
                 if not any(key in part.lower() for key in ("conda", "osgeo", "qgis"))]
        clean["PATH"] = os.pathsep.join([str(bundled), str(bundled / "osgeo"), *paths])
    subprocess.run([str(executable), "--cli", f"--settings={settings_file}"],
                   cwd=executable.parent, env=clean, check=True)
    return corrected_pair(output)

def corrected_pair(folder):
    """Return the single L2W/L2R pair in the given scene directory."""
    pairs = []
    for l2w in Path(folder).glob("*_L2W.nc"):
        l2r = l2w.with_name(l2w.name.replace("_L2W.nc", "_L2R.nc"))
        if l2r.is_file():
            pairs.append((l2w, l2r))
    if len(pairs) != 1:
        raise ValueError("Choose a folder containing exactly one matching ACOLITE L2W/L2R pair.")
    return pairs[0]

def read_rrs(path):
    """Read the ACOLITE Rrs bands as wavelength-indexed data."""
    with xr.open_dataset(path) as ds:
        bands = [key for key in ds.data_vars if re.fullmatch(r"Rrs_\d+(\.\d+)?", key)]
        bands.sort(key=lambda key: float(key.split("_")[-1]))
        if not bands:
            raise ValueError("No Rrs bands found in the ACOLITE L2W file.")
        rrs = xr.concat([ds[key] for key in bands],
                        dim=xr.IndexVariable("wavelength", [float(key.split("_")[-1]) for key in bands])).load()
        rrs = rrs.assign_coords(latitude=ds.lat.load(), longitude=ds.lon.load())
    rrs.name = "Rrs"
    rrs.attrs = {"long_name": "Remote-sensing reflectance", "units": "sr⁻¹"}
    rrs.wavelength.attrs["units"] = "nm"
    return rrs

def plot_spectrum(rrs, latitude, longitude):
    """Plot the closest complete native spectrum within 2 km."""
    distance = 111.2 * np.hypot(
        rrs.latitude.values - latitude,
        (rrs.longitude.values - longitude) * np.cos(np.deg2rad(latitude)),
    )
    valid = (distance <= 2) & np.isfinite(rrs.values).all(axis=0)
    if not valid.any():
        raise ValueError("No valid spectrum within 2 km. Enter a nearby water coordinate.")
    row, col = np.unravel_index(np.argmin(np.where(valid, distance, np.inf)), valid.shape)
    spectrum = rrs.isel({rrs.dims[1]: row, rrs.dims[2]: col})
    fig, ax = plt.subplots(figsize=(7, 3.5), layout="constrained")
    ax.plot(rrs.wavelength, spectrum, "o-", color="#086788")
    ax.set(xlabel="Wavelength (nm)", ylabel="Rrs (sr⁻¹)",
           title=f"Sentinel-2 MSI | {float(spectrum.latitude):.4f}, {float(spectrum.longitude):.4f}")
    ax.grid(alpha=0.25)
    return fig

class _ScalerUnpickler(pickle.Unpickler):
    def find_class(self, module, name):
        safe = {
            ("preprocess", "RobustMinMaxScaler"): RobustMinMaxScaler,
            ("preprocess", "LogScaler"): LogScaler,
            ("collections", "OrderedDict"): OrderedDict,
            ("torch._utils", "_rebuild_tensor_v2"): torch._utils._rebuild_tensor_v2,
            ("torch.storage", "_load_from_bytes"): lambda b: torch.load(
                io.BytesIO(b), map_location="cpu", weights_only=True
            ),
        }
        if (module, name) not in safe:
            raise pickle.UnpicklingError(f"Unexpected MSI scaler type: {module}.{name}")
        return safe[(module, name)]

def predict(l2w, product, work, model_dir=None):
    """Thin wrapper around the tested Sentinel-2 model and scalers."""
    folder, bands, encoder, decoder, vmax, units = MODELS[product]
    work, l2w = Path(work), Path(l2w)
    def model_file(name):
        relative = f"model/{folder}/{name}"
        if model_dir is None:
            return fetch_support(relative, work / ".support")
        candidate = Path(model_dir) / folder / name
        if hashlib.sha256(candidate.read_bytes()).hexdigest() != ASSETS[relative]:
            raise ValueError(f"Model file does not match the reviewed version: {candidate.name}")
        return candidate

    device = torch.device("cuda:0" if torch.cuda.is_available() else "cpu")
    model = MoE_VAE(
        input_dim=len(bands), output_dim=1, latent_dim=16, encoder_hidden_dims=encoder,
        decoder_hidden_dims=decoder, activation="leakyrelu", use_norm="layer",
        use_dropout=False, use_softplus_output=product == "chla", num_experts=4,
        k=2, noisy_gating=True,
    ).to(device)
    model.load_state_dict(torch.load(model_file("best_model_minloss.pth"), map_location=device, weights_only=True))
    model.eval()
    out = work / "model-outputs" / folder / l2w.stem
    out.mkdir(parents=True, exist_ok=True)
    if product == "chla":
        test, rrs, mask, lat, lon = preprocess_emit_data_minmax(
            nc_path=str(l2w), diff_before_norm=False, diff_after_norm=False,
            full_band_wavelengths=np.array(bands), use_spectral_mask=False,
        )
        infer_and_visualize_single_model_EMIT_minmax(
            model=model, test_loader=test, Rrs=rrs, mask=mask, latitude=lat, longitude=lon,
            save_folder=str(out), rgb_nc_file=None, structure_name=l2w.stem,
            log_offset=1, vmin=0, vmax=vmax, predictions_only=True,
        )
    else:
        with model_file("scalers_Rrs_real.pkl").open("rb") as stream:
            input_scaler = _ScalerUnpickler(stream).load()
        with torch.serialization.safe_globals([RobustMinMaxScaler, LogScaler]):
            output_scaler = torch.load(model_file("scaler.pt"), map_location="cpu", weights_only=True)
        test, rrs, mask, lat, lon = preprocess_emit_data_Robust(
            nc_path=str(l2w), scaler_Rrs=input_scaler,
            full_band_wavelengths=np.array(bands), use_spectral_mask=False,
        )
        infer_and_visualize_single_model_EMIT_Robust(
            model=model, test_loader=test, Rrs=rrs, mask=mask, latitude=lat, longitude=lon,
            save_folder=str(out), rgb_nc_file=None, structure_name=l2w.stem,
            TSS_scalers_dict=output_scaler, vmin=0, vmax=vmax, predictions_only=True,
        )
    result = np.load(out / f"{l2w.stem}.npy", allow_pickle=False)
    with xr.open_dataset(l2w) as ds:
        lat, lon = ds.lat.values, ds.lon.values
    if result.shape != (lat.size, 3) or not np.allclose(
        result[:, 1].reshape(lon.shape), lon, atol=1e-4, rtol=0, equal_nan=True
    ):
        raise ValueError("Prediction does not match the L2W geolocation grid.")
    return xr.DataArray(result[:, 2].reshape(lat.shape), dims=("y", "x"), name=product,
                        coords={"latitude": (("y", "x"), lat), "longitude": (("y", "x"), lon)},
                        attrs={"units": units, "long_name": LABELS[product][0]})

def viz_water_quality(chla, tss, acdom, l2r):
    """Plot all three estimates over the matching ACOLITE rhos RGB."""
    with xr.open_dataset(l2r) as rgb_ds:
        same_grid = np.array_equal(chla.latitude.values, rgb_ds.lat.values, equal_nan=True)
        same_grid &= np.array_equal(chla.longitude.values, rgb_ds.lon.values, equal_nan=True)
        if not same_grid:
            raise ValueError("L2R and L2W are not on the same geolocation grid.")
        names = sorted(k for k in rgb_ds.data_vars if re.fullmatch(r"rhos_\d+(\.\d+)?", k))
        bands = [min(names, key=lambda k: abs(float(k.split("_")[-1]) - w)) for w in (665, 560, 492)]
        rgb = np.stack([rgb_ds[k].values for k in bands], axis=-1)
    rgb = np.clip(np.nan_to_num(rgb, nan=0.0) / 0.15, 0, 1) ** (1 / 2.2)
    fig, axes = plt.subplots(1, 3, figsize=(13, 4.2), layout="constrained")
    for arr, ax in zip((chla, tss, acdom), axes):
        label, unit = LABELS[arr.name]
        ax.imshow(rgb)
        layer = ax.imshow(np.ma.masked_invalid(arr.values), vmin=0, vmax=MODELS[arr.name][4],
                          cmap="turbo", alpha=0.87)
        ax.set(title=label)
        ax.set_axis_off()
        fig.colorbar(layer, ax=ax, orientation="horizontal", label=unit, shrink=0.75)
    return fig


ASSETS = {'s2_cdse.py': 'e1612f68ead49d2dee053427b2fc775cec9b0c22de07ce50b996608ea143b99c', 'model/aCDOM440/best_model_minloss.pth': '2d04ac06fd9c5bc182954deb705c6f1b30065cb32457095e23f20fdea00bfe24', 'model/aCDOM440/scaler.pt': 'ca238bd17eecf11beffb1fa72d9fe7fd0eca055e42c451690c04433ac37467e8', 'model/aCDOM440/scalers_Rrs_real.pkl': '3e0aeb6cf5f40f4b3d18fdad3e588f71c71528ee98cbfc1bc999a23f8a30d81f', 'model/Chl-a/best_model_minloss.pth': '2c1eb61c77063a15e59cb49f13e55997e4ecffe2af96ba18c3d274ce6fdda1d7', 'model/TSS/best_model_minloss.pth': '9cafdc3b5e667c097139de7b9083c02c4fe19628683c77e27ff80594a46482cb', 'model/TSS/scaler.pt': '07bc2b094929bdb8d83b85fb2f5b5e60330e66b892b8316c7dab83ff05b0f898', 'model/TSS/scalers_Rrs_real.pkl': '673b337875437f76ffc4ad5fd15e75c54a500ccd9ba0cbc810a060e6d9f9a09d'}
