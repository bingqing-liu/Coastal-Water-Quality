"""Interactive native-pixel spectra for ACOLITE EMIT Level-2 Water files."""

import base64
from io import BytesIO
import re

import hypercoast
from ipyleaflet import CircleMarker, ImageOverlay
from ipywidgets import HTML, HBox, Image, Layout, VBox
from matplotlib import colormaps
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from netCDF4 import Dataset
import numpy as np
from PIL import Image as PILImage
from scipy.spatial import cKDTree


_EARTH_RADIUS_M = 6_371_008.8


def _float_array(value):
    return np.ma.filled(value.astype("float32"), np.nan)


def _xyz(lat, lon):
    lat, lon = np.deg2rad(lat), np.deg2rad(lon)
    return np.column_stack(
        (np.cos(lat) * np.cos(lon), np.cos(lat) * np.sin(lon), np.sin(lat))
    )


class _Scene:
    def __init__(self, path):
        self.path = path
        with Dataset(path) as ds:
            self.lat = _float_array(ds["lat"][:])
            self.lon = _float_array(ds["lon"][:])
            bands = []
            for name in ds.variables:
                match = re.fullmatch(r"Rrs_(\d+(?:\.\d+)?)", name)
                if match and 400 <= float(match[1]) <= 900:
                    bands.append((float(match[1]), name))
            if not bands:
                raise ValueError("No native Rrs bands between 400 and 900 nm.")
            self.wavelengths, self.variables = zip(*sorted(bands))
            self.green_nm, green = min(bands, key=lambda band: abs(band[0] - 559))
            self.green = _float_array(ds[green][:])

        if self.lat.ndim != 2 or self.lat.shape != self.lon.shape or self.lat.shape != self.green.shape:
            raise ValueError("Expected 2-D lat, lon, and Rrs on the same native grid.")
        self.geo = np.isfinite(self.lat) & np.isfinite(self.lon) & (abs(self.lat) <= 90)
        self.valid = self.geo & np.isfinite(self.green) & (self.green > 0)
        if not self.valid.any():
            raise ValueError("No pixels with positive finite green-band Rrs.")
        # Index all geolocated pixels, including masked ones. A click must not
        # jump to a nearby valid pixel simply because the nearest is masked.
        self.flat = np.flatnonzero(self.geo)
        self.tree = cKDTree(_xyz(self.lat[self.geo], self.lon[self.geo]))

    def pick(self, lat, lon, max_distance_m):
        distance, index = self.tree.query(_xyz([lat], [lon])[0])
        row, col = np.unravel_index(self.flat[index], self.lat.shape)
        if distance * _EARTH_RADIUS_M > max_distance_m or not self.valid[row, col]:
            return None
        with Dataset(self.path) as ds:
            rrs = [_float_array(ds[name][row, col]).item() for name in self.variables]
        return row, col, np.array(rrs)

    def overlay(self, max_distance_m):
        lat, lon = self.lat[self.geo], self.lon[self.geo]
        # Keep dateline-crossing swaths continuous in the viewport.
        origin = float(lon[0])
        lon = (lon - origin + 180) % 360 - 180 + origin
        pad = 0.001
        south, north = max(-85.05, float(lat.min()) - pad), min(85.05, float(lat.max()) + pad)
        west, east = float(lon.min()) - pad, float(lon.max()) + pad
        if south >= north:
            raise ValueError("Scene is outside the Web Mercator display extent.")
        # Leaflet's image is linear in Web Mercator, not in latitude.
        y = np.arcsinh(np.tan(np.deg2rad([north, south])))
        lat_grid = np.rad2deg(np.arctan(np.sinh(np.linspace(*y, 640))))
        xx, yy = np.meshgrid(np.linspace(west, east, 640), lat_grid)
        d, index = self.tree.query(_xyz(yy.ravel(), xx.ravel()), workers=-1)
        pixels = self.flat[index].reshape(xx.shape)
        shown = self.green.ravel()[pixels]
        valid = self.valid.ravel()[pixels] & (d.reshape(xx.shape) * _EARTH_RADIUS_M <= max_distance_m)
        low, high = np.percentile(self.green[self.valid], [2, 98])
        scale = (shown - low) / (high - low) if high > low else np.full_like(shown, 0.5)
        rgba = (colormaps["viridis"](np.clip(scale, 0, 1)) * 255).astype("uint8")
        rgba[..., 3] = np.where(valid, 235, 0)
        buffer = BytesIO()
        PILImage.fromarray(rgba).save(buffer, format="PNG")
        uri = "data:image/png;base64," + base64.b64encode(buffer.getvalue()).decode("ascii")
        return ImageOverlay(url=uri, bounds=((south, west), (north, east)),
                            name=f"ACOLITE L2W Rrs at {self.green_nm:g} nm")


def rrs_spectrum_map(l2w, *, max_distance_m=130):
    """Return a Jupyter widget that plots the nearest native ACOLITE Rrs spectrum.

    The map overlay is for display only. Missing bands appear as gaps,
    and the preceding valid selection is shown dashed for comparison.
    """
    if not np.isfinite(max_distance_m) or max_distance_m <= 0:
        raise ValueError("max_distance_m must be positive and finite.")
    scene = _Scene(l2w)
    overlay = scene.overlay(max_distance_m)
    (south, west), (north, east) = overlay.bounds
    center = ((south + north) / 2, (west + east) / 2)
    # Set a usable initial scale before JavaScript is connected.
    span = max(north - south, (east - west) * np.cos(np.deg2rad(center[0])))
    zoom = int(np.clip(np.floor(np.log2(400 / span)), 1, 15))
    m = hypercoast.Map(center=center, zoom=zoom)
    m.layout = Layout(flex="1 1 350px", min_width="0", height="370px")
    m.add_layer(overlay)
    pin = CircleMarker(location=center, radius=7, color="#c45a24", fill_opacity=0.35)
    status = HTML(f"Click a colored water pixel. Map: Rrs at {scene.green_nm:g} nm.")
    plot = Image(format="png", layout=Layout(width="100%"))
    current = reference = None

    def on_click(**event):
        nonlocal current, reference
        if event.get("type") != "click":
            return
        lat, lon = event["coordinates"]
        hit = scene.pick(lat, lon, max_distance_m)
        if hit is None:
            if pin in m.layers:
                m.remove_layer(pin)
            status.value = "No valid Rrs at this pixel. Choose a colored water pixel."
            plot.value = b""
            return

        row, col, y = hit
        index = (row, col)
        if current is not None and current[0] != index:
            reference = current
        current = (index, y)
        pixel_lon = float(scene.lon[row, col])
        pin.location = (float(scene.lat[row, col]), (pixel_lon - lon + 180) % 360 - 180 + lon)
        if pin not in m.layers:
            m.add_layer(pin)
        status.value = (f"{pin.location[0]:.5f}, {pixel_lon:.5f} | "
                        f"native row {row}, column {col} (zero-based)")
        fig = Figure(figsize=(5.2, 3.3), layout="constrained")
        FigureCanvasAgg(fig)
        ax = fig.subplots()
        if reference is not None:
            ax.plot(scene.wavelengths, reference[1], "--", lw=1.3,
                    color="#487991", label="Previous pixel")
        ax.plot(scene.wavelengths, y, "o-", ms=2.3, lw=1.3,
                color="#bd4f21", label="Selected pixel")
        ax.set(xlim=(400, 900), xlabel="Wavelength (nm)", ylabel=r"Rrs (sr$^{-1}$)")
        ax.grid(alpha=0.2)
        ax.legend(frameon=False, fontsize=8)
        buffer = BytesIO()
        fig.savefig(buffer, format="png", dpi=125)
        plot.value = buffer.getvalue()

    m.on_interaction(on_click)
    return HBox([m, VBox([status, plot], layout=Layout(flex="1 1 340px", min_width="0"))],
                layout=Layout(flex_flow="row wrap", width="100%"))
