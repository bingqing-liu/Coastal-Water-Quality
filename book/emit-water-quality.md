# EMIT water quality: step by step

Follow one scene from NASA EMIT imagery to maps of chlorophyll-a (Chl-a), total suspended solids (TSS), and colored dissolved organic matter absorption at 440 nm, aCDOM(440). This tutorial uses the released inference workflow; training code and training data are not included.

Run the cells in order in Jupyter, or read and copy the code from the website. The website shows example outputs but does not run Python in your browser.

{download}`Download the Jupyter notebook (.ipynb) <emit-water-quality.ipynb>`

## 1. Set up the tools

Clone or download the [Coastal Water Quality repository](https://github.com/bingqing-liu/Coastal-Water-Quality) and open the notebook in a **Python 3.11** Jupyter kernel. If you start with Level 1B, also install [ACOLITE 20251013.0](https://github.com/acolite/acolite/releases/tag/20251013.0). If you already have a compatible ACOLITE Level-2 Water (L2W) file, ACOLITE and an Earthdata login are not needed for inference.

```python
from pathlib import Path
import subprocess
import sys
from uuid import uuid4

# Set this to the cloned repository if Jupyter is open elsewhere.
root_override = None
here = Path.cwd()
candidates = [Path(root_override).expanduser()] if root_override else [here, here.parent]
root = next((p.resolve() for p in candidates
             if (p / "emit/workflow/run_workflow.py").is_file()), None)
if root is None:
    raise FileNotFoundError("Set root_override to the Coastal-Water-Quality folder.")

# Uncomment once to install the inference dependencies into this kernel.
# subprocess.run([sys.executable, "-m", "pip", "install", "-r",
#                 str(root / "emit/workflow/requirements.txt")], check=True)

run_dir = root / "emit-tutorial-output" / uuid4().hex[:8]
print("Repository:", root)
print("This run will write to:", run_dir)
```

![Python 3.11, ACOLITE for Level 1B, and Earthdata Login for downloads](../assets/emit-tutorial-20241006/step-1-setup.png)

*Setup checklist. With an existing compatible L2W file, you can skip ACOLITE and Earthdata Login.*

(select-a-scene-and-run)=

## 2. Select a scene and run

The example is the **October 6, 2024, 15:17 UTC coastal Texas scene**. NASA’s [EMIT Level-1B radiance product](https://doi.org/10.5067/EMIT/EMITL1BRAD.001) provides matching RAD and OBS NetCDF files for each granule. Put both in the folder below or set `download = True` to download the granule with your [NASA Earthdata Login](https://urs.earthdata.nasa.gov/). To browse scenes on a map before choosing a granule, use [Earthdata Search](https://search.earthdata.nasa.gov/search?q=EMITL1BRAD). Do not enter credentials in the notebook source.

```python
granule = "EMIT_L1B_RAD_001_20241006T151732_2428010_015"
input_dir = root / "emit-tutorial-data"
download = False
existing_l2w = None  # Or Path("/path/to/scene_L2W.nc") to reuse corrected data.

rad = input_dir / f"{granule}.nc"
obs = input_dir / f"{granule.replace('_RAD_', '_OBS_', 1)}.nc"

if existing_l2w is None:
    if download and not (rad.is_file() and obs.is_file()):
        import earthaccess

        auth = earthaccess.login()
        if not auth.authenticated:
            raise RuntimeError("Sign in to NASA Earthdata and rerun this cell.")
        matches = earthaccess.search_data(
            short_name="EMITL1BRAD", granule_name=granule, count=3
        )
        if len(matches) != 1:
            raise RuntimeError(f"Expected one matching granule; found {len(matches)}.")
        input_dir.mkdir(parents=True, exist_ok=True)
        earthaccess.download(matches, str(input_dir))

    missing = [p.name for p in (rad, obs) if not p.is_file()]
    if missing:
        raise FileNotFoundError(f"Place these files in {input_dir}: {', '.join(missing)}")
    print("RAD:", rad.name)
    print("OBS:", obs.name)
else:
    print("Reusing:", existing_l2w)
```

![EMIT top-of-atmosphere RGB quicklook of coastal Texas](../assets/emit-tutorial-20241006/step-2-toa-rgb.png)

*October 6, 2024 scene before atmospheric correction, shown as an EMIT top-of-atmosphere RGB preview.*

## 3. Apply ACOLITE atmospheric correction

ACOLITE converts at-sensor radiance into aquatic remote-sensing reflectance (Rrs, sr⁻¹). The published template uses Dark Spectrum Fitting, a nominal 1600 nm brightness mask at 0.10 (actual band 1603 nm for this scene), and negative-reflectance screening over 420–730 nm. These settings are not necessarily optimal for every scene. This step can take time.

```python
if existing_l2w is not None:
    l2w = Path(existing_l2w).expanduser().resolve()
else:
    acolite_dir = Path("/path/to/acolite")  # Edit this path.
    names = ("acolite.exe", "acolite")
    executable = next((p for name in names
                       for p in (acolite_dir / name, acolite_dir / "dist/acolite" / name)
                       if p.is_file()), None)
    if executable is None:
        raise FileNotFoundError("Set acolite_dir to your installed ACOLITE folder.")
    corrected = run_dir / "acolite"
    subprocess.run([sys.executable, str(root / "emit/preprocess.py"), str(rad),
                    "--acolite", str(executable), "--output", str(corrected)], check=True)
    files = sorted(corrected.glob("*_L2W.nc"))
    if len(files) != 1:
        raise RuntimeError(f"Expected one corrected L2W file, got {len(files)}.")
    l2w = files[0]

if not l2w.is_file():
    raise FileNotFoundError(l2w)
print(l2w.name)
```

![Map of corrected green-band aquatic remote-sensing reflectance](../assets/emit-tutorial-20241006/step-3-corrected-rrs.png)

*ACOLITE L2W green-band Rrs. Blank areas have no valid retrieval for this band; the ring marks the spectrum plotted next. The map display clips at the 2nd and 98th percentiles.*

## 4. Inspect the corrected Rrs

Check that the Level-2 file contains aquatic Rrs bands before running the model. This cell plots a single valid pixel near the center of the array using the original bands between 420 and 730 nm. It does not smooth the spectrum. The pixel is an input check, not a field match-up.

```python
import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np

with nc.Dataset(l2w) as ds:
    bands = sorted(
        (float(name.split("_", 1)[1]), name)
        for name in ds.variables
        if name.startswith("Rrs_")
        and 420 <= float(name.split("_", 1)[1]) <= 730
    )
    if not bands:
        raise ValueError("The file has no visible Rrs bands. Use ACOLITE L2W.")
    wave, variables = zip(*bands)
    ref = min(bands, key=lambda b: abs(b[0] - 560))[1]
    green = np.ma.filled(ds[ref][:].astype("float32"), np.nan)
    rows, cols = np.nonzero(np.isfinite(green) & (green > 0))
    if not len(rows):
        raise ValueError("No positive valid pixels in the green reference band.")
    k = np.argmin((rows - green.shape[0]/2)**2 + (cols - green.shape[1]/2)**2)
    row, col = int(rows[k]), int(cols[k])
    spectrum = [float(np.ma.filled(ds[v][row, col].astype("float32"), np.nan))
                for v in variables]

plt.figure(figsize=(7, 3))
plt.plot(wave, spectrum, "o-", ms=3)
plt.xlabel("Wavelength (nm)")
plt.ylabel("Rrs (sr⁻¹)")
plt.title(f"Unsmoothed ACOLITE Rrs: row {row}, column {col}")
plt.tight_layout()
plt.show()
```

![Unsmoothed 420–730 nm reflectance spectrum at the tutorial pixel](../assets/emit-tutorial-20241006/step-4-rrs-spectrum.png)

*The tutorial cell selects this same valid pixel. Each dot is a native L2W band; the lines connect the dots without smoothing.*

## 5. Run pretrained water-quality inference

Pass the checked L2W file to the published inference workflow. It uses the released weights and fitted scalers to estimate **Chl-a**, **TSS**, and **aCDOM(440)**. It does not train a model. The output folder must be new; if rerunning this cell, make a new run folder.

```python
products = run_dir / f"products-{uuid4().hex[:8]}"
subprocess.run([sys.executable, str(root / "emit/workflow/run_workflow.py"),
                "--l2w", str(l2w), "--output", str(products)], check=True)

for name in ("predictions.nc", "predictions.npz", "chla.png", "tss.png", "acdom.png"):
    p = products / name
    if not p.is_file():
        raise FileNotFoundError(p)
    print(f"{p.name}: {p.stat().st_size:,} bytes")
```

![Valid pixel count for each of the three EMIT water-quality products](../assets/emit-tutorial-20241006/step-5-inference-output.png)

*This run saved all three retrievals and exported both NetCDF and NumPy outputs.*

## 6. Display and interpret the maps

The three maps use the units shown on their color bars. The default display ranges are 0–30 mg m⁻³ for Chl-a, 0–30 g m⁻³ for TSS, and approximately 0.213–0.8 m⁻¹ for aCDOM(440). The display limits do not change the values saved in the NetCDF and NumPy files. NoData flags mark pixels without a valid retrieval; these are satellite estimates, not in situ measurements.

```python
from IPython.display import Image, display

for name in ("chla.png", "tss.png", "acdom.png"):
    display(Image(filename=str(products / name)))
```

**Example maps: coastal Texas, October 6, 2024**

![Example EMIT chlorophyll-a map](../assets/emit-tutorial-20241006/chla.png)

![Example EMIT total suspended solids map](../assets/emit-tutorial-20241006/tss.png)

![Example EMIT aCDOM(440) map](../assets/emit-tutorial-20241006/acdom.png)

## One-command alternative

For the same Texas scene, set your ACOLITE folder and use a fresh output directory. To use local inputs, replace the granule option with `--rad path/to/EMIT_L1B_RAD_....nc` and keep its matching OBS file in the same directory.

```sh
python emit/workflow/run_workflow.py --granule EMIT_L1B_RAD_001_20241006T151732_2428010_015 --acolite-dir "/path/to/acolite" --output ./emit-example
```
