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


def scene_paths(scene_name, *, data_dir=None):
    """Resolve the two companion scene files and create their download directory."""
    if not scene_name.startswith("EMIT_L1B_RAD_") or not scene_name.replace("_", "").isalnum():
        raise ValueError("Enter an EMIT Level-1B RAD granule name without .nc.")
    data_dir = Path(data_dir or _REPO / "emit-data").expanduser().resolve()
    data_dir.mkdir(parents=True, exist_ok=True)
    return (data_dir / f"{scene_name}.nc",
            data_dir / f"{scene_name.replace('_RAD_', '_OBS_', 1)}.nc")


def needs_download(rad, obs):
    return not (rad.is_file() and obs.is_file())


def require_match(results, scene_name):
    if not results:
        raise ValueError(f"Scene not found: {scene_name}")
    return results


def verify_scene_pair(rad, obs):
    if needs_download(rad, obs):
        raise FileNotFoundError(f"Expected both RAD and OBS files in {rad.parent}")
    print(f"Ready: {rad.name} and {obs.name}")


def download_scene(scene_name, *, data_dir=None):
    """Download or reuse the paired EMIT Level-1B RAD and OBS files."""
    import hypercoast

    rad, obs = scene_paths(scene_name, data_dir=data_dir)
    if needs_download(rad, obs):
        hypercoast.nasa_earth_login(persist=False)
        scenes = hypercoast.search_emit(short_name="EMITL1BRAD", granule_name=scene_name, count=1)
        hypercoast.download_emit(require_match(scenes, scene_name), out_dir=str(rad.parent))
    verify_scene_pair(rad, obs)
    return rad


def correct_scene(rad, *, settings=None, acolite=None, output_dir=None, show_preview=True):
    """Run ACOLITE and return the L2W file, with an optional default preview."""

    if acolite is None and _in_colab():
        from colab_setup import install_acolite
        acolite = install_acolite(_REPO / "acolite-runtime")
    if acolite is None:
        acolite = os.getenv("ACOLITE") or shutil.which("acolite")
    if not acolite:
        raise ValueError('Set the local executable with correct_scene(rad, acolite="/path/to/acolite").')
    run_dir = Path(output_dir or _REPO / "emit-output" / uuid4().hex[:8]).expanduser().resolve()
    directory = run_dir / "acolite"
    command = [sys.executable, str(_REPO / "emit/preprocess.py"), str(Path(rad).expanduser().resolve()),
               "--acolite", str(Path(acolite).expanduser().resolve()), "--output", str(directory)]
    if settings is not None:
        command.extend(["--settings", str(Path(settings).expanduser().resolve())])
    subprocess.run(command, check=True)
    l2w = next(directory.glob("*_L2W.nc"))
    if show_preview:
        plot_rrs_preview(l2w, output_path=run_dir / "rrs.png")
    return l2w


def plot_rrs_preview(l2w, *, wavelength=559, output_path=None):
    """Plot the nearest native band from an existing L2W file over TOA RGB."""
    from IPython.display import Image, display
    from rgb_overlays import make_rrs_overlay

    output_path = output_path or Path(l2w).parent / f"rrs_preview_{wavelength:g}nm.png"
    path = make_rrs_overlay(l2w, output_path, wavelength=wavelength)
    display(Image(filename=str(path)))
    return path


def show_spectrum(l2w, *, wavelength=559):
    """Display the click-to-spectrum viewer for the current notebook runtime."""
    from IPython.display import display
    from rrs_explorer import colab_rrs_spectrum_map, rrs_spectrum_map

    if _in_colab():
        colab_rrs_spectrum_map(l2w, wavelength=wavelength)
    else:
        display(rrs_spectrum_map(l2w, wavelength=wavelength))


def show_product_overlay(l2w, prediction, *, output_dir):
    """Display one HyperCoast water-quality result on the matching RGB."""
    from IPython.display import Image, display
    from rgb_overlays import make_product_overlay

    path = make_product_overlay(l2w, prediction, output_dir)
    display(Image(filename=str(path)))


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
