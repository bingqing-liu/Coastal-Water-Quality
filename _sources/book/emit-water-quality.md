# EMIT water quality: step by step

The EMIT inference release produces **chlorophyll-a (Chl-a), total suspended solids (TSS), and colored dissolved organic matter absorption at 440 nm (aCDOM₄₄₀)**. It includes pretrained checkpoints and the fitted scalers needed to run them, not training code or training data.

## 1. Set up the tools

[Download the repository](https://github.com/bingqing-liu/Coastal-Water-Quality) and open a terminal in it. In a separate Python 3.11 environment, install the inference dependencies:

```sh
python -m pip install -r emit/workflow/requirements.txt
```

Install [ACOLITE 20251013.0](https://github.com/acolite/acolite/releases/tag/20251013.0) for your operating system. For automatic download, configure [NASA Earthdata Login](https://urs.earthdata.nasa.gov/) for [earthaccess](https://earthaccess.readthedocs.io/). Never put your Earthdata credentials in the repository.

## 2. Select a scene and run

This example uses the October 6, 2024, 15:17 UTC coastal Texas scene. Replace the ACOLITE path with the installation directory on your computer:

```sh
python emit/workflow/run_workflow.py --granule EMIT_L1B_RAD_001_20241006T151732_2428010_015 --acolite-dir "/path/to/acolite" --output ./emit-example
```

The command looks up the NASA granule and downloads the matching **L1B radiance (RAD)** and **observation (OBS)** files. If you already have both, put them in the same folder and use `--rad /path/to/radiance.nc` instead of `--granule`. Use a new output directory for every run.

## 3. Atmospheric correction and prediction

ACOLITE applies Dark Spectrum Fitting and writes `*_L2W.nc` with aquatic remote-sensing reflectance (Rrs). The template tested for this example uses a **1600 nm SWIR brightness mask at 0.10** (actual band 1603 nm for this granule) and negative-reflectance screening over **420–730 nm**. These settings are not assumed to be optimal for every scene.

The workflow applies the released models and their fitted scalers to the valid Rrs pixels. Use `--l2w /path/to/scene_L2W.nc` in place of `--granule` if you have an L2W made with the same template and want to skip download and atmospheric correction.

## 4. Read the maps and data

- `chla.png`: Chl-a in mg m⁻³, displayed from 0 to 30.
- `tss.png`: TSS in g m⁻³, displayed from 0 to 30.
- `acdom.png`: aCDOM₄₄₀ in m⁻¹, displayed from about 0.213 to 0.8.
- `predictions.nc` and `predictions.npz`: native-grid arrays with geolocation. Invalid retrievals remain NoData.

These are satellite-derived estimates, not in situ measurements. Color limits affect only the maps. For comparisons, keep the limits fixed and distinguish changes in valid-pixel coverage from changes in values at pixels retained in both runs.

[Inference source and pretrained files on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/tree/main/emit)
