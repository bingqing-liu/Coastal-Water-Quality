# Try EMIT water quality with a sample scene

Try the pretrained EMIT water-quality workflow with a **1.9 MB coastal Texas sample**. It contains ACOLITE-corrected aquatic remote-sensing reflectance (Rrs) from October 6, 2024. **No Earthdata login or ACOLITE installation is needed for this sample.** It is not NASA Level-2A surface reflectance.

[Download the sample NetCDF](https://raw.githubusercontent.com/bingqing-liu/Coastal-Water-Quality/main/assets/emit-sample-20241006/EMIT_20241006_sample_L2W.nc) · [Use your own EMIT imagery](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html)

Clone or download the [repository](https://github.com/bingqing-liu/Coastal-Water-Quality) for the inference code and model weights. Use a Python 3.11 Jupyter kernel. HyperCoast is used when available for downloads; it is not required for inference.

{download}`Download the sample notebook (.ipynb) <emit-sample.ipynb>`

## 1. Get the sample

This first cell finds the repository and the bundled L2W file. If the sample is missing, it uses HyperCoast to fetch the same public file, with a standard Python fallback.

```python
from pathlib import Path
import subprocess
import sys

root_override = None  # Set the repository path if Jupyter is open elsewhere.
here = Path.cwd()
paths = [Path(root_override).expanduser()] if root_override else [here, here.parent]
root = next((p.resolve() for p in paths
             if (p / "emit/workflow/run_workflow.py").is_file()), None)
if root is None:
    raise FileNotFoundError("Set root_override to the Coastal-Water-Quality folder.")

# Uncomment once to install the model's inference dependencies.
# subprocess.run([sys.executable, "-m", "pip", "install", "-r",
#                 str(root / "emit/workflow/requirements.txt")], check=True)

sample = root / "assets/emit-sample-20241006/EMIT_20241006_sample_L2W.nc"
if not sample.is_file():
    url = "https://raw.githubusercontent.com/bingqing-liu/Coastal-Water-Quality/main/assets/emit-sample-20241006/EMIT_20241006_sample_L2W.nc"
    sample.parent.mkdir(parents=True, exist_ok=True)
    try:
        import hypercoast
    except ImportError:
        from urllib.request import urlretrieve
        urlretrieve(url, sample)
    else:
        hypercoast.download_file(url, str(sample), quiet=True)
print(sample.name)
```

![The small coastal Texas L2W teaching crop, displayed at 559 nm](../assets/emit-sample-20241006/sample-input-l2w.png)

## 2. Look at the Rrs spectrum

Choose a valid pixel near the center of the crop. The dots are the original corrected bands; the lines connect them without smoothing.

```python
import matplotlib.pyplot as plt
import netCDF4 as nc
import numpy as np

with nc.Dataset(sample) as ds:
    bands = sorted((float(n[4:]), n) for n in ds.variables if n.startswith("Rrs_"))
    green = min(bands, key=lambda band: abs(band[0] - 560))[1]
    block = np.ma.filled(ds[green][:], np.nan)
    rows, cols = np.nonzero(np.isfinite(block) & (block > 0))
    k = np.argmin((rows - block.shape[0]/2)**2 + (cols - block.shape[1]/2)**2)
    row, col = int(rows[k]), int(cols[k])
    rrs = [float(np.ma.filled(ds[n][row, col], np.nan)) for _, n in bands]

plt.plot([nm for nm, _ in bands], rrs, "o-", markersize=3)
plt.xlabel("Wavelength (nm)")
plt.ylabel("Rrs (sr⁻¹)")
plt.show()
```

![Unsmoothed reflectance spectrum from the sample crop](../assets/emit-sample-20241006/sample-spectrum.png)

## 3. Run the model and open the maps

The existing workflow uses the pretrained weights to make Chl-a, TSS, and aCDOM(440) maps and exports the underlying values as NetCDF and NumPy arrays. The sample has 7,665 valid retrieval pixels for each product.

```python
from uuid import uuid4
from IPython.display import Image, display

out = root / "emit-tutorial-output" / f"sample-{uuid4().hex[:8]}"
subprocess.run([sys.executable, str(root / "emit/workflow/run_workflow.py"),
                "--l2w", str(sample), "--output", str(out)], check=True)
for name in ("chla.png", "tss.png", "acdom.png"):
    display(Image(filename=str(out / name)))
```

![Chlorophyll-a, total suspended solids, and aCDOM maps of the same small Texas crop](../assets/emit-sample-20241006/sample-water-quality.png)

## Find your own scene with HyperCoast

Follow [HyperCoast's EMIT workshop](https://hypercoast.org/workshops/emit/#search-for-emit-data) to search by date or explore scene footprints. **For this workflow, search for Level-1B radiance (`EMITL1BRAD`), not the workshop's default Level-2A surface reflectance.** HyperCoast uses NASA Earthdata for discovery and authentication; use your Earthdata account when downloading NASA granules.

```python
import hypercoast

results, footprints = hypercoast.search_emit(
    bbox=(-97.1, 28.1, -96.0, 29.1),
    temporal=("2024-10-06", "2024-10-06"),
    short_name="EMITL1BRAD",
    count=10,
    return_gdf=True,
)
if not footprints.empty:
    display(footprints.explore())
```

Once you have chosen a granule, use the [full EMIT tutorial](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html) to obtain its matching RAD and OBS files, run ACOLITE, and check the corrected Rrs. For provenance, this teaching crop is based on the [NASA EMIT Level-1B radiance product](https://doi.org/10.5067/EMIT/EMITL1BRAD.001), granule `EMIT_L1B_RAD_001_20241006T151732_2428010_015`. It retains the native pixels without resampling.
