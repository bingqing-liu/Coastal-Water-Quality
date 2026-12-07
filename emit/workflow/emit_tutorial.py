"""Small, notebook-friendly entry points for the EMIT water-quality tutorial."""

from pathlib import Path
import os
import shutil
import subprocess
import sys
from uuid import uuid4

_REPO = Path(__file__).resolve().parents[2]


def _in_colab():
    try:
        from google.colab import output
    except ImportError:
        return False
    return True


def download_scene(scene_name, *, data_dir=None):
    """Download or reuse the paired EMIT Level-1B RAD and OBS files."""
    import hypercoast

    if not scene_name.startswith("EMIT_L1B_RAD_") or not scene_name.replace("_", "").isalnum():
        raise ValueError("Enter an EMIT Level-1B RAD granule name without .nc.")
    data_dir = Path(data_dir or _REPO / "emit-data").expanduser().resolve()
    rad = data_dir / f"{scene_name}.nc"
    obs = data_dir / f"{scene_name.replace('_RAD_', '_OBS_', 1)}.nc"
    if not (rad.is_file() and obs.is_file()):
        hypercoast.nasa_earth_login(persist=False)
        scenes = hypercoast.search_emit(short_name="EMITL1BRAD", granule_name=scene_name, count=1)
        if not scenes:
            raise ValueError(f"Scene not found: {scene_name}")
        data_dir.mkdir(parents=True, exist_ok=True)
        hypercoast.download_emit(scenes, out_dir=str(data_dir))
    if not (rad.is_file() and obs.is_file()):
        raise FileNotFoundError(f"Expected both RAD and OBS files in {data_dir}")
    print(f"Ready: {rad.name} and {obs.name}")
    return rad


def correct_scene(rad, *, acolite=None, output_dir=None):
    """Run the ACOLITE command line, show Rrs over RGB, and return the L2W file."""
    from IPython.display import Image, display
    from rgb_overlays import make_rrs_overlay

    if acolite is None and _in_colab():
        from colab_setup import install_acolite
        acolite = install_acolite(_REPO / "acolite-runtime")
    if acolite is None:
        acolite = os.getenv("ACOLITE") or shutil.which("acolite")
    if not acolite:
        raise ValueError('Set the local executable with correct_scene(rad, acolite="/path/to/acolite").')
    run_dir = Path(output_dir or _REPO / "emit-output" / uuid4().hex[:8]).expanduser().resolve()
    directory = run_dir / "acolite"
    subprocess.run(
        [sys.executable, str(_REPO / "emit/preprocess.py"), str(Path(rad).expanduser().resolve()),
         "--acolite", str(Path(acolite).expanduser().resolve()), "--output", str(directory)],
        check=True,
    )
    l2w = next(directory.glob("*_L2W.nc"))
    display(Image(filename=str(make_rrs_overlay(l2w, run_dir / "rrs.png"))))
    return l2w


def show_spectrum(l2w):
    """Display the click-to-spectrum viewer for the current notebook runtime."""
    from IPython.display import display
    from rrs_explorer import colab_rrs_spectrum_map, rrs_spectrum_map

    if _in_colab():
        colab_rrs_spectrum_map(l2w)
    else:
        display(rrs_spectrum_map(l2w))


def map_water_quality(l2w, *, output_dir=None):
    """Run pretrained inference, display RGB overlays, and return the output folder."""
    from IPython.display import Image, display
    from rgb_overlays import make_product_overlays

    l2w = Path(l2w).expanduser().resolve()
    products = Path(output_dir or l2w.parent / "water-quality").expanduser().resolve()
    subprocess.run(
        [sys.executable, str(_REPO / "emit/workflow/run_workflow.py"), "--l2w", str(l2w),
         "--output", str(products)],
        check=True,
    )
    for path in make_product_overlays(l2w, products / "predictions.npz", products / "rgb-overlays"):
        display(Image(filename=str(path)))
    print(f"Saved maps and predictions to {products}")
    return products
