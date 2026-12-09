"""Public, inference-only functions for Coastal Water Quality."""

from hashlib import file_digest
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

__all__ = ["predict_emit_water_quality", "predict_emit_chla", "predict_emit_tss", "predict_emit_acdom"]
_HERE = Path(__file__).resolve().parent


def _verify_bundled_artifacts():
    """Verify the bundled weights and fitted scalers before deserialization."""
    for line in (_HERE / "SHA256SUMS").read_text(encoding="utf-8").splitlines():
        expected, filename = line.split(maxsplit=1)
        with (_HERE / filename).open("rb") as handle:
            if file_digest(handle, "sha256").hexdigest() != expected:
                raise RuntimeError(f"Checksum mismatch for bundled artifact: {filename}")


def predict_emit_water_quality(l2w, *, output_dir=None):
    """Return Chl-a, TSS, and aCDOM(440) on the native EMIT swath.

    l2w
        Local ACOLITE EMIT Level-2 Water NetCDF containing the Rrs_* variables.
        NASA EMIT Level-2A surface reflectance is not an accepted input.
    output_dir
        Optional new directory where predictions.nc and predictions.npz are
        saved. Without it, outputs are temporary and the returned xarray
        Dataset is loaded into memory before the temporary files are removed.

    This function runs the repository's pretrained models on CPU. It does not
    download a scene, run atmospheric correction, or plot anything.
    """
    return _predict(l2w, output_dir=output_dir)


def predict_emit_chla(l2w, *, output_dir=None):
    """Run only chlorophyll-a inference and return its geolocated DataArray (mg m-3)."""
    return _predict(l2w, output_dir=output_dir, product="chla")


def predict_emit_tss(l2w, *, output_dir=None):
    """Run only total suspended solids inference and return its geolocated DataArray (g m-3)."""
    return _predict(l2w, output_dir=output_dir, product="tss")


def predict_emit_acdom(l2w, *, output_dir=None):
    """Run only aCDOM(440) inference and return its geolocated DataArray (m-1)."""
    return _predict(l2w, output_dir=output_dir, product="acdom")


def _predict(l2w, *, output_dir, product=None):
    import xarray as xr
    from netCDF4 import Dataset

    source = Path(l2w).expanduser().resolve(strict=True)
    if not source.is_file():
        raise ValueError(f"Expected a local ACOLITE L2W NetCDF file: {source}")
    with Dataset(source) as ds:
        geo = [ds.variables.get(key) for key in ("lat", "lon")]
        if (not any(key.startswith("Rrs_") for key in ds.variables)
                or any(var is None or var.ndim != 2 for var in geo)
                or geo[0].shape != geo[1].shape):
            raise ValueError("Expected ACOLITE EMIT L2W with Rrs_* bands and matched 2-D lat/lon.")

    _verify_bundled_artifacts()

    def predict(destination):
        command = [sys.executable, str(_HERE / "run_workflow.py"), "--l2w", str(source),
                   "--output", str(destination), "--predictions-only"]
        if product is not None:
            command.extend(["--products", product])
        result = subprocess.run(command, capture_output=True, text=True)
        if result.returncode:
            details = result.stderr.strip() or result.stdout.strip()
            raise RuntimeError(f"EMIT prediction failed:\n{details}")
        with xr.open_dataset(destination / "predictions.nc", engine="netcdf4") as ds:
            ds = ds.set_coords(["lat", "lon"])
            return (ds if product is None else ds[product]).load()

    if output_dir is not None:
        destination = Path(output_dir).expanduser().resolve()
        if destination.exists():
            raise FileExistsError(f"Choose a new prediction directory: {destination}")
        return predict(destination)
    with TemporaryDirectory(prefix="cwq-emit-") as directory:
        return predict(Path(directory) / "predictions")


from .pace import predict_pace_acdom, predict_pace_chla, predict_pace_tss, predict_pace_water_quality

__all__ += ['predict_pace_acdom', 'predict_pace_chla', 'predict_pace_tss', 'predict_pace_water_quality']
