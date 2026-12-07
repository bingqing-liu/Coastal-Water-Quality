"""Export the three water-quality predictions on the native EMIT swath."""

from datetime import datetime, timezone
from pathlib import Path
import re

from netCDF4 import Dataset
import numpy as np


_FIELDS = ("chla", "tss", "acdom")


def save_emit_water_quality(l2w, products, *, source_rad, output_dir):
    """Write a dated NetCDF with exactly three retrievals plus lat/lon coordinates."""
    if set(products.data_vars) != set(_FIELDS):
        raise ValueError("Expected exactly chla, tss, and acdom.")
    if any(products[field].dims != ("y", "x") for field in _FIELDS):
        raise ValueError("Expected all three predictions on the native y/x grid.")
    if any(name not in products.coords for name in ("lat", "lon")):
        raise ValueError("Expected latitude and longitude coordinates for the native swath.")

    source_rad = Path(source_rad)
    match = re.fullmatch(r"EMIT_L1B_RAD_\d{3}_(\d{8}T\d{6})_\d+_\d+\.nc", source_rad.name)
    if not match:
        raise ValueError("Pass the complete original EMIT Level-1B RAD filename as source_rad.")
    scene_start = datetime.strptime(match[1], "%Y%m%dT%H%M%S").replace(tzinfo=timezone.utc)
    l2w = Path(l2w)
    with Dataset(l2w) as source:
        timestamp = datetime.fromisoformat(source.getncattr("isodate"))
        if timestamp.tzinfo is None:
            timestamp = timestamp.replace(tzinfo=timezone.utc)
        timestamp = timestamp.astimezone(timezone.utc)
        for name in ("lat", "lon"):
            native = np.ma.filled(source[name][:].astype("float32"), np.nan)
            coord = products.coords[name]
            if (coord.dims != ("y", "x") or coord.shape != native.shape
                    or not np.allclose(coord.values, native, rtol=0, atol=1e-6, equal_nan=True)):
                raise ValueError(f"Prediction {name} does not match the input EMIT swath.")

    date = scene_start.date().isoformat()
    target = Path(output_dir) / f"EMIT_L2_CoastalWQ_{source_rad.name.removeprefix('EMIT_L1B_RAD_')}"
    target.parent.mkdir(parents=True, exist_ok=True)
    if target.exists():
        raise FileExistsError(f"Output already exists: {target}")
    export = products[list(_FIELDS)].assign_attrs(
        title="EMIT Coastal Water Quality: Chl-a, TSS, and aCDOM(440)",
        sensor="ISS EMIT",
        acquisition_date=date,
        time_coverage_start=scene_start.isoformat(),
        acolite_observation_time=timestamp.isoformat(),
        source_rad=source_rad.name,
        source_l2w=l2w.name,
        geolocation="Native EMIT swath with 2-D latitude and longitude",
    )
    encoding = {name: {"zlib": True, "complevel": 4, "shuffle": True}
                for name in (*_FIELDS, "lat", "lon")}
    export.to_netcdf(target, engine="netcdf4", format="NETCDF4", encoding=encoding)
    return target
