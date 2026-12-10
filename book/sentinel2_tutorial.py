"""Notebook-only visualisation and ACOLITE setup helpers."""
import os
from pathlib import Path
import re
import subprocess

import matplotlib.pyplot as plt
import numpy as np
import xarray as xr

DISPLAY_LIMITS = {"chla": 30, "tss": 50, "acdom": 5}


LABELS = {
    "chla": ("Chlorophyll-a", "mg m⁻³"),
    "tss": ("Total suspended solids", "g m⁻³"),
    "acdom": ("CDOM absorption at 440 nm", "m⁻¹"),
}


def correct_scene(safe, acolite_dir, output, *, s2_target_res=60,
                  l2w_mask_wave=1600, l2w_mask_threshold=0.1):
    """Run the previously tested ACOLITE package with the displayed settings."""
    safe, output = Path(safe).resolve(), Path(output).resolve()
    acolite_dir = Path(acolite_dir).resolve()
    name = "acolite.exe" if os.name == "nt" else "acolite"
    executable = acolite_dir / "dist" / "acolite" / name
    if not executable.is_file():
        raise FileNotFoundError(f"Select the extracted ACOLITE folder: cannot find {executable}")
    output.mkdir(parents=True, exist_ok=True)
    settings_file = output / "acolite_settings.txt"
    settings = f"""s2_target_res={s2_target_res}
polygon=None
limit=None
atmospheric_correction=True
atmospheric_correction_method=radcor
l2w_parameters=Rrs_*
rgb_rhot=True
rgb_rhos=True
map_l2w=False
l2w_mask_wave={l2w_mask_wave}
l2w_mask_threshold={l2w_mask_threshold}
new_path=None
"""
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
        layer = ax.imshow(np.ma.masked_invalid(arr.values), vmin=0, vmax=DISPLAY_LIMITS[arr.name],
                          cmap="turbo", alpha=0.87)
        ax.set(title=label)
        ax.set_axis_off()
        fig.colorbar(layer, ax=ax, orientation="horizontal", label=unit, shrink=0.75)
    return fig
