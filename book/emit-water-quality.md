# EMIT water quality: step by step

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/emit-water-quality.ipynb)

Enter an EMIT **Level-1B scene name**, download it with HyperCoast, correct it with ACOLITE, inspect its Rrs spectrum, and map chlorophyll-a (Chl-a), total suspended solids (TSS), and CDOM absorption at 440 nm (aCDOM).

**In Colab:** Click **Open in Colab**, connect a runtime, and run Steps 1–4 in order. The first two steps install the needed packages and the pinned Linux ACOLITE release. Have your [NASA Earthdata account](https://urs.earthdata.nasa.gov/) ready for the scene download. A full scene download and atmospheric correction take time.

**In local JupyterLab:** Clone the [repository](https://github.com/bingqing-liu/Coastal-Water-Quality). From its root, install the Python 3.11 dependencies with `python -m pip install jupyterlab hypercoast -r emit/workflow/requirements.txt`. Install [ACOLITE 20251013.0](https://github.com/acolite/acolite/releases/tag/20251013.0), then open this notebook and set the executable path in Step 2. The workflow uses pretrained models; it does not train them.

{download}`Download the Jupyter notebook (.ipynb) <emit-water-quality.ipynb>`

(select-a-scene-and-run)=

## 1. Enter a scene name and download it with HyperCoast

Replace `scene_name` to process a different granule. HyperCoast downloads the paired RAD and OBS files from NASA Earthdata. If both files are already in the data folder, it reuses them.

```python
from pathlib import Path
import subprocess
import sys

try:
    from google.colab import output as colab_output
except ImportError:
    colab_output = None
in_colab = colab_output is not None

scene_name = "EMIT_L1B_RAD_001_20241006T151732_2428010_015"
root = Path.cwd()
if in_colab:
    root = Path("/content/Coastal-Water-Quality")
    if not root.exists():
        subprocess.run(
            ["git", "clone", "--depth", "1",
             "https://github.com/bingqing-liu/Coastal-Water-Quality.git", str(root)],
            check=True,
        )
    subprocess.run(
        [sys.executable, "-m", "pip", "install", "-q", "hypercoast",
         "-r", str(root / "emit/workflow/requirements.txt")],
        check=True,
    )
elif root.name == "book":
    root = root.parent

import hypercoast

data_dir = root / "emit-data"
rad = data_dir / f"{scene_name}.nc"
obs = data_dir / f"{scene_name.replace('_RAD_', '_OBS_', 1)}.nc"

if not (rad.is_file() and obs.is_file()):
    hypercoast.nasa_earth_login(persist=False)
    scenes = hypercoast.search_emit(
        short_name="EMITL1BRAD", granule_name=scene_name, count=1
    )
    if not scenes:
        raise ValueError(f"Scene not found: {scene_name}")
    data_dir.mkdir(parents=True, exist_ok=True)
    hypercoast.download_emit(scenes, out_dir=str(data_dir))

if not (rad.is_file() and obs.is_file()):
    raise FileNotFoundError("The RAD and OBS files must both be in emit-data.")
print(rad.name, obs.name, sep="\n")
```

![Uncorrected EMIT RGB browse image](../assets/emit-tutorial-20241006/step-2-toa-rgb.png)

*October 6, 2024, coastal Texas: top-of-atmosphere RGB preview, before correction.*

## 2. Correct the scene with ACOLITE

In Colab the Linux release installs automatically. For local JupyterLab, set `acolite` to your ACOLITE executable (`acolite.exe` on Windows, `acolite` on macOS/Linux). This step applies the repository’s aquatic-processing template and writes a Level-2 Water NetCDF file containing remote-sensing reflectance (Rrs).

```python
from IPython.display import Image, display
from uuid import uuid4

sys.path.insert(0, str(root / "emit" / "workflow"))
from rgb_overlays import make_rrs_overlay

if in_colab:
    from colab_setup import install_acolite
    acolite = install_acolite(root / "acolite-runtime")
else:
    acolite = Path("/path/to/acolite.exe")  # Set this for local runs.

run_dir = root / "emit-output" / uuid4().hex[:8]
l2_dir = run_dir / "acolite"

subprocess.run(
    [sys.executable, str(root / "emit/preprocess.py"), str(rad),
     "--acolite", str(acolite), "--output", str(l2_dir)],
    check=True,
)
l2w = next(l2_dir.glob("*_L2W.nc"))
display(Image(filename=str(make_rrs_overlay(l2w, run_dir / "rrs.png"))))
```

![Corrected ACOLITE L2W green-band Rrs map](../assets/emit-tutorial-20241006/step-3-corrected-rrs.png)

*Corrected Rrs at 559 nm over the same scene’s EMIT top-of-atmosphere RGB. The orange ring marks the pixel used below.*

## 3. Click a water pixel to inspect its Rrs spectrum

Run this cell in Colab or JupyterLab. Click a colored water pixel to plot its unsmoothed, native ACOLITE L2W spectrum (400–900 nm, sr⁻¹). Click a second pixel to compare it with the first (dashed line). The RGB underneath is for orientation, not an input to the spectrum or the model. A masked or off-scene click shows no data. The static webpage and GitHub preview show only the example below.

```python
from rrs_explorer import colab_rrs_spectrum_map, rrs_spectrum_map

if in_colab:
    colab_rrs_spectrum_map(l2w)
else:
    display(rrs_spectrum_map(l2w))
```

![Observed ACOLITE Rrs spectrum](../assets/emit-tutorial-20241006/step-4-rrs-spectrum.png)

*Static example: unsmoothed 420–730 nm Rrs from the orange-ring pixel in Step 2.*

## 4. Produce the water-quality maps

Run the published pretrained model on the corrected scene. The notebook shows three water-quality maps over the same scene’s EMIT RGB. The output folder also contains geolocated predictions in NetCDF and NumPy. Water-quality values are satellite estimates, not field measurements.

```python
from rgb_overlays import make_product_overlays

products = run_dir / "water-quality"
subprocess.run(
    [sys.executable, str(root / "emit/workflow/run_workflow.py"),
     "--l2w", str(l2w), "--output", str(products)],
    check=True,
)
for filename in make_product_overlays(l2w, products / "predictions.npz",
                                      products / "rgb-overlays"):
    display(Image(filename=str(filename)))
```

![Chlorophyll-a map](../assets/emit-tutorial-20241006/chla.png)

![Total suspended solids map](../assets/emit-tutorial-20241006/tss.png)

![CDOM absorption at 440 nm map](../assets/emit-tutorial-20241006/acdom.png)

To find other scenes by map or date, see the [HyperCoast EMIT workshop](https://hypercoast.org/workshops/emit/#search-for-emit-data). Select the Level-1B `EMITL1BRAD` collection for this workflow.
