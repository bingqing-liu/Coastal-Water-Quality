"""Display ACOLITE EMIT water products over same-scene TOA RGB.

Regridding and alpha blending here are for the figures only; neither changes
the native Rrs or the retrievals in the NetCDF and NumPy outputs.
"""
from pathlib import Path
import re

from matplotlib import colormaps, colors, ticker
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.cm import ScalarMappable
from matplotlib.figure import Figure
from netCDF4 import Dataset
import numpy as np
from scipy.spatial import cKDTree


def _values(variable):
    return np.ma.filled(variable[:].astype(np.float32), np.nan)


def _geo(ds):
    return _values(ds["lat"]), _values(ds["lon"])


def _check_grid(expected, actual, name):
    if any(a.shape != b.shape or not np.allclose(a, b, rtol=0, atol=1e-6, equal_nan=True)
           for a, b in zip(expected, actual, strict=True)):
        raise ValueError(f"{name} does not match the native L2W geolocation grid.")


def _band(ds, prefix, target, *, limits=None):
    candidates = []
    for k in ds.variables:
        m = re.fullmatch(rf"{prefix}_(\d+(?:\.\d+)?)", k)
        if m and (limits is None or limits[0] <= float(m[1]) <= limits[1]):
            candidates.append((float(m[1]), k))
    if not candidates:
        raise ValueError(f"No {prefix} spectral bands found.")
    return min(candidates, key=lambda pair: abs(pair[0] - target))


def rrs_preview_band(ds, wavelength):
    """Find the nearest native Rrs band within the preview wavelength range."""
    if not np.isfinite(wavelength) or not 400 <= wavelength <= 900:
        raise ValueError("Choose a preview wavelength between 400 and 900 nm.")
    return _band(ds, "Rrs", wavelength, limits=(400, 900))


def _rgb_path(l2w, rgb_source):
    if rgb_source is not None:
        return Path(rgb_source)
    l2w = Path(l2w)
    prefix = l2w.stem.removesuffix("_L2W")
    for product in ("L1R", "L2R"):
        candidate = l2w.with_name(f"{prefix}_{product}.nc")
        if candidate.is_file():
            return candidate
    raise FileNotFoundError("Pass the matching ACOLITE L1R or L2R NetCDF as rgb_source.")


def rgb_on_l2w(l2w, rgb_source=None):
    """Read stretched EMIT TOA RGB (664/552/470 nm nominal) on the L2W grid.

    Returns an RGBA image as uint8 in native row/column order, with alpha zero
    outside the source scene. Fails on mismatched geolocation instead of
    silently overlaying an unrelated or misaligned RGB.
    """
    with Dataset(l2w) as ds:
        geo = _geo(ds)
        date = getattr(ds, "isodate", None)
    with Dataset(_rgb_path(l2w, rgb_source)) as ds:
        if date and getattr(ds, "isodate", date) != date:
            raise ValueError("RGB and L2W refer to different scenes.")
        _check_grid(geo, _geo(ds), "RGB source")
        rgb = np.stack([_values(ds[_band(ds, "rhot", nm)[1]]) for nm in (665, 550, 470)], axis=-1)
    valid = np.isfinite(rgb).all(axis=-1) & np.isfinite(geo[0]) & np.isfinite(geo[1])
    if not valid.any():
        raise ValueError("The matching EMIT RGB has no finite pixels.")
    low = np.percentile(rgb[valid], 2, axis=0)
    high = np.percentile(rgb[valid], 98, axis=0)
    scaled = np.clip((rgb - low) / np.maximum(high - low, 1e-6), 0, 1) ** 0.85
    rgba = np.zeros((*valid.shape, 4), dtype=np.uint8)
    rgba[valid, :3] = np.round(scaled[valid] * 255).astype(np.uint8)
    rgba[valid, 3] = 255
    return rgba


class _DisplayGrid:
    def __init__(self, geo):
        lat, lon = geo
        valid = np.isfinite(lat) & np.isfinite(lon)
        self.valid_indices = np.flatnonzero(valid)
        latitude, longitude = lat[valid], lon[valid]
        if latitude.size < 2:
            raise ValueError("L2W has insufficient finite geolocation.")
        center = float(longitude[0])
        longitude = (longitude - center + 180) % 360 - 180 + center
        west, east = float(longitude.min()), float(longitude.max())
        south, north = float(latitude.min()), float(latitude.max())
        if not (west < east and south < north):
            raise ValueError("L2W geolocation does not cover a two-dimensional extent.")
        self.extent = (west, east, south, north)
        self.cos_lat = max(np.cos(np.deg2rad(np.median(latitude))), 0.02)
        samples = np.column_stack((longitude * self.cos_lat, latitude))
        index = cKDTree(samples)
        # Select all geolocated source pixels, not only unmasked retrievals.
        # Exclude screen cells too far from the swath, including internal gaps.
        step = np.median(index.query(samples[::499], k=2)[0][:, 1])
        tolerance = max(float(step) * 1.35, 1e-7)
        width, height = 1100, 1050
        x = west + (np.arange(width) + 0.5) * (east - west) / width
        y = north - (np.arange(height) + 0.5) * (north - south) / height
        xx, yy = np.meshgrid(x, y)
        dist, nearest = index.query(np.column_stack((xx.ravel() * self.cos_lat, yy.ravel())), workers=-1)
        self.pixel = self.valid_indices[nearest].reshape(xx.shape)
        self.inside = dist.reshape(xx.shape) <= tolerance

    def rectified(self, values, fill):
        if values.ndim == 3:
            result = values.reshape(-1, values.shape[-1])[self.pixel]
        else:
            result = values.ravel()[self.pixel]
        result[~self.inside] = fill
        return result


def _draw(grid, background, data, output, title, colorbar_label, lim, cmap, alpha, marker=None, datestr=""):
    z = grid.rectified(data, np.nan)
    norm = colors.Normalize(*lim, clip=True)
    color_map = colormaps[cmap].copy()
    color_map.set_bad((0, 0, 0, 0))
    rgba = color_map(norm(np.ma.masked_invalid(z)), bytes=True)
    rgba[..., 3] = np.where(np.isfinite(z), round(255 * alpha), 0)
    fig = Figure(figsize=(7.35, 6.7), facecolor="white", layout="constrained")
    FigureCanvasAgg(fig)
    ax = fig.subplots()
    ax.imshow(background, extent=grid.extent, interpolation="nearest", origin="upper")
    ax.imshow(rgba, extent=grid.extent, interpolation="nearest", origin="upper")
    ax.set(xlabel="Longitude", ylabel="Latitude", aspect=1 / grid.cos_lat)
    ax.tick_params(axis="both", labelsize=9, length=3)
    ax.xaxis.set_major_locator(ticker.MaxNLocator(6))
    ax.yaxis.set_major_locator(ticker.MaxNLocator(6))
    ax.set_title(title, loc="left", fontweight="semibold", pad=23, fontsize=15)
    ax.text(0, 1.013, f"EMIT{datestr}  |  Same-scene TOA RGB underneath",
            transform=ax.transAxes, fontsize=9, color="#40555d", va="bottom")
    if marker is not None:
        row, col, lat, lon = marker
        center = sum(grid.extent[:2]) / 2
        lon = (lon - center + 180) % 360 - 180 + center
        ax.plot(lon, lat, "o", markerfacecolor="none", markeredgecolor="white",
                markeredgewidth=3.4, markersize=11)
        ax.plot(lon, lat, "o", markerfacecolor="none", markeredgecolor="#e9982b",
                markeredgewidth=2, markersize=11)
    below = bool(np.any(z < lim[0]))
    above = bool(np.any(z > lim[1]))
    extend = "both" if below and above else "min" if below else "max" if above else "neither"
    bar = fig.colorbar(ScalarMappable(norm=norm, cmap=color_map), ax=ax, orientation="horizontal",
                       shrink=0.82, aspect=35, pad=0.07, extend=extend)
    bar.set_label(colorbar_label, fontsize=10)
    bar.ax.tick_params(labelsize=9)
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(output, dpi=170, facecolor="white")
    return output


def make_rrs_overlay(l2w, output_path, *, wavelength=559, rgb_source=None, marker=None):
    """Save a selected native Rrs band on EMIT RGB; marker is optional (row, col)."""
    with Dataset(l2w) as ds:
        geo = _geo(ds)
        date = getattr(ds, "isodate", "")[:10]
        wave, key = rrs_preview_band(ds, wavelength)
        rrs = _values(ds[key])
    good = np.isfinite(rrs) & (rrs > 0)
    if not good.any():
        raise ValueError(f"No positive finite Rrs at {wave:g} nm to plot.")
    rrs = np.where(good, rrs, np.nan)
    low, high = np.percentile(rrs[good], (2, 98))
    if low == high:
        high = float(low) + 1e-7
    grid = _DisplayGrid(geo)
    background = grid.rectified(rgb_on_l2w(l2w, rgb_source), 0)
    if marker is not None:
        row, col = marker
        marker = (row, col, geo[0][row, col], geo[1][row, col])
    return _draw(grid, background, rrs, output_path,
                 f"Corrected Rrs ({wave:g} nm)", r"Rrs (sr$^{-1}$)",
                 (low, high), "viridis", 0.78, marker, f"  |  {date}" if date else "")


_PRODUCT_SPECS = (
    ("chla", "Chlorophyll-a", r"Chl-a (mg m$^{-3}$)", (0, 30)),
    ("tss", "Total suspended solids", r"TSS (g m$^{-3}$)", (0, 30)),
    ("acdom", "CDOM absorption at 440 nm", r"aCDOM(440) (m$^{-1}$)", (0, 1)),
)


def make_product_overlays(l2w, predictions, output_dir, *, rgb_source=None):
    """Save Chl-a, TSS, and aCDOM PNG overlays from the workflow's predictions.npz."""
    with Dataset(l2w) as ds:
        geo = _geo(ds)
        date = getattr(ds, "isodate", "")[:10]
    grid = _DisplayGrid(geo)
    background = grid.rectified(rgb_on_l2w(l2w, rgb_source), 0)
    paths = []
    with np.load(predictions, allow_pickle=False) as ds:
        _check_grid(geo, (ds["lat"], ds["lon"]), "Predictions")
        for key, title, label, limits in _PRODUCT_SPECS:
            data = ds[key]
            if data.shape != geo[0].shape or not np.isfinite(data).any():
                raise ValueError(f"No valid retrieval field on the native grid for {key}.")
            paths.append(_draw(grid, background, data, Path(output_dir) / f"{key}.png",
                               title, label, limits, "jet", 0.78, datestr=f"  |  {date}" if date else ""))
    return tuple(paths)

def make_product_overlay(l2w, prediction, output_dir, *, rgb_source=None):
    """Render one geolocated prediction DataArray over its same-scene EMIT RGB."""
    key = prediction.name
    spec = next((spec for spec in _PRODUCT_SPECS if spec[0] == key), None)
    if spec is None:
        raise ValueError(f"Unknown EMIT water-quality product: {key}")
    _, title, label, limits = spec
    with Dataset(l2w) as ds:
        geo = _geo(ds)
        date = getattr(ds, "isodate", "")[:10]
    _check_grid(geo, (prediction["lat"].values, prediction["lon"].values), "Prediction")
    data = prediction.values
    if data.shape != geo[0].shape or not np.isfinite(data).any():
        raise ValueError(f"No valid retrieval field on the native grid for {key}.")
    grid = _DisplayGrid(geo)
    background = grid.rectified(rgb_on_l2w(l2w, rgb_source), 0)
    return _draw(grid, background, data, Path(output_dir) / f"{key}.png", title, label,
                 limits, "jet", 0.78, datestr=f"  |  {date}" if date else "")
