# EMIT water quality: step by step

[![Open in Colab](https://colab.research.google.com/assets/colab-badge.svg)](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/emit-water-quality.ipynb)

Enter an EMIT **Level-1B scene name**, download it with HyperCoast, correct it with ACOLITE, inspect its Rrs spectrum, and map chlorophyll-a (Chl-a), total suspended solids (TSS), and CDOM absorption at 440 nm (aCDOM).

**In Colab:** Click **Open in Colab**, connect a runtime, run **Setup** once, then run Steps 1–5 in order. Colab installs ACOLITE automatically. Have your [NASA Earthdata account](https://urs.earthdata.nasa.gov/) ready for the scene download. A full scene download and atmospheric correction take time.

**In local JupyterLab or VS Code:** Open your local copy of the [Coastal Water Quality repository](https://github.com/bingqing-liu/Coastal-Water-Quality). If you do not have a copy, download or clone it first; it contains the notebook, workflow code, and model files. From that folder, install the workflow dependencies in the Python environment used by your notebook: `python -m pip install "git+https://github.com/bingqing-liu/HyperCoast.git@f222ec40ee8dda1555484892b05ae4e9673c9746" -r emit/workflow/requirements.txt .`. Install [ACOLITE 20251013.0](https://github.com/acolite/acolite/releases/tag/20251013.0), then open this notebook and set the executable path in Step 2. The workflow uses pretrained models; it does not train them.

This tutorial pins the [HyperCoast integration branch](https://github.com/bingqing-liu/HyperCoast/tree/emit-water-quality-api) until these functions are available in upstream HyperCoast. Setup installs it and the Coastal Water Quality inference package in Colab.

{download}`Download the Jupyter notebook (.ipynb) <emit-water-quality.ipynb>`

````{dropdown} Setup (run once)
```python
# @title Setup (run once)
from pathlib import Path
import subprocess
import sys

try:
    from google.colab import output as colab_output
except ImportError:
    colab_output = None
in_colab = colab_output is not None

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
        [sys.executable, "-m", "pip", "install", "-q",
         "git+https://github.com/bingqing-liu/HyperCoast.git@f222ec40ee8dda1555484892b05ae4e9673c9746",
         "-r", str(root / "emit/workflow/requirements.txt"), str(root)],
        check=True,
    )
elif root.name == "book":
    root = root.parent

sys.path.insert(0, str(root / "emit" / "workflow"))
import hypercoast
from emit_tutorial import (
    scene_paths, needs_download, require_match, verify_scene_pair,
    correct_scene, plot_rrs_preview, show_spectrum, show_product_overlay,
)
print("Setup complete.")
```
````

(select-a-scene-and-run)=

## 1. Download an EMIT scene

Set the Level-1B granule name. HyperCoast searches NASA Earthdata and downloads the matching radiance (RAD) and observation geometry (OBS) files. If both are already on disk, this cell reuses them.

```python
scene_name = "EMIT_L1B_RAD_001_20241006T151732_2428010_015"
rad, obs = scene_paths(scene_name)
if needs_download(rad, obs):
    hypercoast.nasa_earth_login(persist=False)
    granules = hypercoast.search_emit(short_name="EMITL1BRAD", granule_name=scene_name, count=1)
    hypercoast.download_emit(require_match(granules, scene_name), out_dir=str(rad.parent))
verify_scene_pair(rad, obs)
```

![Uncorrected EMIT RGB browse image](../assets/emit-tutorial-20241006/step-2-toa-rgb.png)

*October 6, 2024, coastal Texas: top-of-atmosphere RGB preview, before correction.*

## 2. Correct the scene with ACOLITE

**Input and correction.** Use the Level-1B radiance (RAD) file with its matching observation geometry (OBS) file in the same directory. The example uses ACOLITE's Dark Spectrum Fitting (DSF) atmospheric correction. The [settings template](https://github.com/bingqing-liu/Coastal-Water-Quality/blob/main/emit/acolite_settings.txt) enables atmospheric correction and requests remote-sensing reflectance (Rrs) for all available bands as `Rrs_*`.

**Water-quality screening.** These are the settings for this example, not thresholds for every scene:

| Screen | Example setting |
| --- | --- |
| SWIR non-water mask | Flag top-of-atmosphere reflectance above 0.10 at the band nearest 1600 nm (1603 nm in this EMIT scene). |
| Cirrus mask | Flag top-of-atmosphere reflectance above 0.12 at 1014 nm. |
| Negative water reflectance | Apply the negative-reflectance screen across 420–730 nm. |

**Run from the command line, not the GUI.** The notebook adds the input and output paths to the template, saves it as `run_settings.txt`, and runs the command below. Colab installs the Linux executable automatically. For a local installation that is not on your PATH, pass `acolite="/path/to/acolite"` to the Python call.

```bash
acolite --cli --settings /path/to/run_settings.txt
```

Run the Python cell below; there is no need to run the shell command separately. The resulting `*_L2W.nc` contains the corrected `Rrs_*` bands, latitude, longitude and quality flags. Step 3 samples this L2W file and Step 4 uses it for inference. The top-of-atmosphere RGB in the map is for orientation only, not input to the water-quality model.

```python
settings = root / "emit/acolite_settings.txt"
l2w = correct_scene(rad, settings=settings, show_preview=False)
print("L2W:", l2w)
print("Run settings:", l2w.with_name("run_settings.txt"))
```

**Choose a preview wavelength.** We start at 559 nm because the green band makes the bay-to-offshore contrast easy to see in this scene, not because it is the best band for every water type. Set `preview_nm` to 440 (blue), 550 (green), 665 (red), or another wavelength from 400 to 900 nm. The plot uses the nearest available native L2W band and labels its actual wavelength; for example, 550 nm selects 552 nm in this scene. Rerun only this cell to change the map, not ACOLITE. The map shows positive, finite values in the selected band. This choice does not change the L2W data, the spectrum's wavelength range, or the model inputs.

```python
preview_nm = 559  # Try 440, 550, or 665 nm
_ = plot_rrs_preview(l2w, wavelength=preview_nm)
```

![Corrected ACOLITE L2W green-band Rrs map](../assets/emit-tutorial-20241006/step-3-corrected-rrs.png)

*Corrected Rrs at 559 nm over the same scene’s EMIT top-of-atmosphere RGB. The orange ring marks the pixel used below.*

## 3. Click a water pixel to inspect its Rrs spectrum

In Colab or JupyterLab, click a colored water pixel to see its native, unsmoothed Rrs spectrum (400–900 nm, sr⁻¹). Click again to compare with the previous pixel (dashed line). The webpage shows a static example. The map uses the preview band you selected above; clicking still plots the full available spectrum from 400 to 900 nm.

```python
show_spectrum(l2w, wavelength=preview_nm)
```

![Observed ACOLITE Rrs spectrum](../assets/emit-tutorial-20241006/step-4-rrs-spectrum.png)

*Static example: unsmoothed 420–730 nm Rrs from the orange-ring pixel in Step 2.*

## 4. Produce the water-quality maps

Each cell calls a different HyperCoast function, so you can run any one product independently. The models use the corrected L2W Rrs spectra; the original EMIT RGB is only the map background. Each prediction is saved as NetCDF and NumPy in its product folder, and the map is saved as a PNG. Choose a fresh output folder name if you rerun inference.

```python
water_quality_dir = l2w.parent / "water-quality"
```

### Chlorophyll-a

```python
chla = hypercoast.predict_emit_chla(l2w, output_dir=water_quality_dir / "chla")
show_product_overlay(l2w, chla, output_dir=water_quality_dir)
```

![Chlorophyll-a map](../assets/emit-tutorial-20241006/chla.png)

### Total suspended solids

```python
tss = hypercoast.predict_emit_tss(l2w, output_dir=water_quality_dir / "tss")
show_product_overlay(l2w, tss, output_dir=water_quality_dir)
```

![Total suspended solids map](../assets/emit-tutorial-20241006/tss.png)

### CDOM absorption at 440 nm

```python
acdom = hypercoast.predict_emit_acdom(l2w, output_dir=water_quality_dir / "acdom")
show_product_overlay(l2w, acdom, output_dir=water_quality_dir)
```

![CDOM absorption at 440 nm map](../assets/emit-tutorial-20241006/acdom.png)

## 5. Save the combined EMIT water-quality product

After running all three cells in Step 4, merge the predictions into one NetCDF named like the example below. The export replaces the input's EMIT_L1B_RAD prefix with EMIT_L2_CoastalWQ and keeps the full granule identifier, including the UTC acquisition timestamp. The original Level-1B filename is kept in the NetCDF metadata and printed separately. It contains Chl-a (mg m⁻³), TSS (g m⁻³), and aCDOM(440) (m⁻¹), with latitude and longitude on the original EMIT swath. No new model run or regridding is needed.

Example export: `EMIT_L2_CoastalWQ_001_20241006T151732_2428010_015.nc`

```python
import xarray as xr
from export_products import save_emit_water_quality

products = xr.merge([chla, tss, acdom], join="exact", compat="equals")
product_file = save_emit_water_quality(l2w, products, source_rad=rad, output_dir=water_quality_dir)
print(f"Source EMIT RAD: {rad.name}")
print(f"Saved product: {product_file}")
```

To find other scenes by map or date, see the [HyperCoast EMIT workshop](https://hypercoast.org/workshops/emit/#search-for-emit-data). Select the Level-1B `EMITL1BRAD` collection for this workflow.
