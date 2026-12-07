# Coastal Water Quality

**Satellite remote sensing for coastal water quality**

This research website brings together **EMIT, PACE, and Sentinel** satellite observations to study water quality in coastal and estuarine waters. The current runnable example uses EMIT to map chlorophyll-a, total suspended solids, and colored dissolved organic matter absorption.

## EMIT Quick Start

The public release includes pretrained models and the fitted scalers needed for inference. No training code or training data is included.

1. From the repository root, use a Python 3.11 environment and install the **inference** dependencies:

   ```sh
   python -m pip install -r emit/workflow/requirements.txt
   ```

2. Install [ACOLITE](https://github.com/acolite/acolite/releases/tag/20251013.0) and put the matching EMIT Level‑1B radiance (RAD) and observation (OBS) files in the same folder.
3. Run the workflow with the path to the RAD file, the ACOLITE installation, and a new output folder:

   ```sh
   python emit/workflow/run_workflow.py --rad "path/to/EMIT_L1B_RAD_YOUR_GRANULE.nc" --acolite-dir "path/to/acolite" --output ./emit-example
   ```

The workflow generates Chl‑a, TSS, and aCDOM(440) maps and saves the predictions as NetCDF and NumPy arrays. If you already have a compatible ACOLITE `*_L2W.nc`, use `--l2w` instead of `--rad` and omit `--acolite-dir`. Use an output directory that does not already exist.

- [Step-by-step EMIT guide](book/emit-water-quality.md)
- [Inference code and pretrained models](emit/workflow/)
- [Coastal Water Quality research website](https://bingqing-liu.github.io/Coastal-Water-Quality/)

For local website builds, see [CONTRIBUTING.md](CONTRIBUTING.md#build-the-website-locally).

## Contributors

We welcome and recognize all contributions. You can see a list of current contributors in the [contributors tab](https://github.com/bingqing-liu/Coastal-Water-Quality/graphs/contributors).

## Website Credits

The documentation website uses the open-source [Jupyter Book project](https://jupyterbook.org/) and the [executablebooks/cookiecutter-jupyter-book template](https://github.com/executablebooks/cookiecutter-jupyter-book). These credits are for the website tooling.
