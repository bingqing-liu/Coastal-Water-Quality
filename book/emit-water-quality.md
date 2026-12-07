# EMIT water quality: step by step

Enter an EMIT **Level-1B scene name**, download it with HyperCoast, correct it with ACOLITE, inspect its Rrs spectrum, and map chlorophyll-a (Chl-a), total suspended solids (TSS), and CDOM absorption at 440 nm (aCDOM).

**Before you start:** Clone the [repository](https://github.com/bingqing-liu/Coastal-Water-Quality). From the repository root, install the Python 3.11 dependencies with `python -m pip install hypercoast -r emit/workflow/requirements.txt`. Install [ACOLITE 20251013.0](https://github.com/acolite/acolite/releases/tag/20251013.0) and have your [NASA Earthdata account](https://urs.earthdata.nasa.gov/) ready. Open the notebook in the repository or its `book/` directory. The workflow uses pretrained models; it does not train them.

{download}`Download the Jupyter notebook (.ipynb) <emit-water-quality.ipynb>`

(select-a-scene-and-run)=

## 1. Enter a scene name and download it with HyperCoast

Replace `scene_name` to process a different granule. HyperCoast downloads the paired RAD and OBS files from NASA Earthdata. If both files are already in the data folder, it reuses them.

```python
from pathlib import Path
import hypercoast

scene_name = "EMIT_L1B_RAD_001_20241006T151732_2428010_015"
root = Path.cwd()
if root.name == "book":
    root = root.parent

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

Set `acolite` to your ACOLITE executable (`acolite.exe` on Windows, `acolite` on macOS/Linux). This step applies the repository’s aquatic-processing template and writes a Level-2 Water NetCDF file containing remote-sensing reflectance (Rrs).

```python
import subprocess
import sys
from uuid import uuid4

acolite = Path("/path/to/acolite.exe")  # Set this to your executable.
run_dir = root / "emit-output" / uuid4().hex[:8]
l2_dir = run_dir / "acolite"

subprocess.run(
    [sys.executable, str(root / "emit/preprocess.py"), str(rad),
     "--acolite", str(acolite), "--output", str(l2_dir)],
    check=True,
)
l2w = next(l2_dir.glob("*_L2W.nc"))
print(l2w.name)
```

![Corrected ACOLITE L2W green-band Rrs map](../assets/emit-tutorial-20241006/step-3-corrected-rrs.png)

*Corrected Rrs at 559 nm for the example scene. The orange ring marks the pixel used below.*

## 3. Look at the corrected Rrs spectrum

Plot the native bands of one valid pixel near the center of the scene. The line connects the observations without smoothing; the units are sr⁻¹.

```python
import matplotlib.pyplot as plt
from netCDF4 import Dataset
import numpy as np

with Dataset(l2w) as ds:
    bands = sorted((float(n[4:]), n) for n in ds.variables
                   if n.startswith("Rrs_") and 420 <= float(n[4:]) <= 730)
    green = min(bands, key=lambda b: abs(b[0] - 560))[1]
    g = np.ma.filled(ds[green][:].astype("float32"), np.nan)
    valid = np.argwhere(np.isfinite(g) & (g > 0))
    row, col = valid[((valid - np.array(g.shape) / 2)**2).sum(axis=1).argmin()]
    spectrum = [float(np.ma.filled(ds[n][row, col].astype("float32"), np.nan))
                for _, n in bands]

plt.plot([nm for nm, _ in bands], spectrum, "o-", markersize=3)
plt.xlabel("Wavelength (nm)")
plt.ylabel("Rrs (sr⁻¹)")
plt.show()
```

![Observed ACOLITE Rrs spectrum](../assets/emit-tutorial-20241006/step-4-rrs-spectrum.png)

*Unsmoothed 420–730 nm Rrs from the orange-ring pixel.*

## 4. Produce the water-quality maps

Run the published pretrained model on the corrected scene. The output folder contains three PNG maps and geolocated predictions in NetCDF and NumPy. Water-quality values are satellite estimates, not field measurements.

```python
from IPython.display import Image, display

products = run_dir / "water-quality"
subprocess.run(
    [sys.executable, str(root / "emit/workflow/run_workflow.py"),
     "--l2w", str(l2w), "--output", str(products)],
    check=True,
)
for filename in ("chla.png", "tss.png", "acdom.png"):
    display(Image(filename=str(products / filename)))
```

![Chlorophyll-a map](../assets/emit-tutorial-20241006/chla.png)

![Total suspended solids map](../assets/emit-tutorial-20241006/tss.png)

![CDOM absorption at 440 nm map](../assets/emit-tutorial-20241006/acdom.png)

To find other scenes by map or date, see the [HyperCoast EMIT workshop](https://hypercoast.org/workshops/emit/#search-for-emit-data). Select the Level-1B `EMITL1BRAD` collection for this workflow.
