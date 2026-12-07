# Coastal Water Quality

## AI-Enabled Hyperspectral and Multispectral Remote Sensing for Aquatic Ecosystems

Coastal Water Quality integrates satellite remote sensing, aquatic optics, field-based bio-optical measurements, and artificial intelligence (AI) to monitor water quality and characterize aquatic ecosystems across inland, estuarine, and coastal waters. We develop transferable algorithms using NASA’s hyperspectral EMIT and PACE observations and multispectral Sentinel-2 MSI observations.

## EMIT Quick Start

1. Enter an EMIT Level-1B scene name and download its RAD and OBS files with HyperCoast.
2. Apply ACOLITE atmospheric correction.
3. Inspect the Rrs spectrum and run the pretrained models to make Chl-a, TSS, and aCDOM(440) maps.

- [Read the step-by-step tutorial online](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html)
- [Preview the Jupyter notebook on GitHub](book/emit-water-quality.ipynb)
- [Inference code and pretrained models](emit/workflow/)

For local website builds, see [CONTRIBUTING.md](CONTRIBUTING.md#build-the-website-locally).

## Research Scope

We use **EMIT (Earth Surface Mineral Dust Source Investigation)**, **PACE (Plankton, Aerosol, Cloud, ocean Ecosystem)**, and **Sentinel-2 MSI (MultiSpectral Instrument)** to link satellite observations to aquatic ecosystem processes across spatial and temporal scales. Our retrieval targets include:

- **Chlorophyll-a (Chl-a):** A proxy for phytoplankton biomass.
- **Total suspended solids (TSS):** The concentration of suspended particulate matter.
- **Colored dissolved organic matter absorption (aCDOM):** Light absorption by colored dissolved organic matter, retrieved at 440 nm in the current EMIT workflow.
- **Phycocyanin (PC):** A pigment-based indicator of cyanobacteria. PC is part of the research scope and is not an output of the current release.

![PACE OCI chlorophyll-a map of the northern Gulf Coast with detailed coastal views](assets/pace-oci-chla-2025-01-16.png)

**What this shows:** PACE OCI mapped chlorophyll-a, an indicator of phytoplankton biomass, along the northern Gulf Coast on January 16, 2025. The colors show satellite-estimated concentrations on a 0–30 mg m⁻³ scale.

## Current Implementation and Upcoming Releases

### EMIT: Available Now

The public EMIT workflow uses pretrained models to retrieve Chl-a, TSS, and aCDOM(440) in optically complex waters. This work is part of the **NASA EMIT Science Team effort**, supported by NASA Grant **80NSSC24K0865**, and advances aquatic applications of spaceborne imaging spectroscopy.

Mission website: [NASA EMIT](https://earth.jpl.nasa.gov/emit/)

### PACE: Coming Soon

PACE-based water-quality retrieval workflows are planned for release as part of the **NASA PACE Science and Applications Team (SAT-3)** effort, supported by NASA Grant **80NSSC24K1415**. We use PACE’s hyperspectral ocean-color observations to characterize diverse aquatic environments and develop algorithms that can transfer across missions.

Mission website: [NASA PACE](https://pace.oceansciences.org/)

### Sentinel-2 MSI: Coming Soon

Sentinel-2 MSI water-quality retrieval algorithms have been developed and are planned for release in this repository. They extend the framework to multispectral imagery and support cross-mission applications.

Mission website: [Copernicus Sentinel-2 (ESA)](https://www.esa.int/Applications/Observing_the_Earth/Copernicus/Sentinel-2)

## Research Objectives

- Advance AI-enabled hyperspectral and multispectral water-quality retrievals.
- Develop globally applicable, transferable bio-optical algorithms.
- Combine the complementary spatial and spectral capabilities of different missions.
- Support long-term water-quality monitoring and aquatic ecosystem assessment.
- Promote open science through accessible algorithms, reproducible workflows, and satellite-derived products.

## Acknowledgments

We thank the NASA EMIT and PACE Science Teams, our research collaborators, and the satellite mission teams that provide open-access Earth observation data.

This project is maintained by the **HyperCoast Lab at Florida State University (FSU)**. Visit the [HyperCoast Lab website](https://bingqingliu.com).

## Contributors

We welcome and recognize all contributions. You can see a list of current contributors in the [contributors tab](https://github.com/bingqing-liu/Coastal-Water-Quality/graphs/contributors).

## Website Credits

The documentation website uses the open-source [Jupyter Book project](https://jupyterbook.org/) and the [executablebooks/cookiecutter-jupyter-book template](https://github.com/executablebooks/cookiecutter-jupyter-book). These credits are for the website tooling.

## Python inference API

### Use HyperCoast

[HyperCoast v0.28.1](https://github.com/opengeos/HyperCoast/releases/tag/v0.28.1) introduced the EMIT prediction functions. Install HyperCoast and the Coastal Water Quality inference package, which supplies the pretrained models:

```bash
python -m pip install "hypercoast>=0.28.1" "git+https://github.com/bingqing-liu/Coastal-Water-Quality.git"
```

```python
import hypercoast

l2w = "scene_L2W.nc"
chla = hypercoast.predict_emit_chla(l2w)
tss = hypercoast.predict_emit_tss(l2w)
acdom = hypercoast.predict_emit_acdom(l2w)
# Or return all three together as an xarray.Dataset:
products = hypercoast.predict_emit_water_quality(l2w)
```

Use the `*_L2W.nc` output from ACOLITE, not NASA's EMIT Level-2A surface reflectance. HyperCoast calls the pretrained models; it does not perform atmospheric correction during inference.

### Use the standalone inference package

If you already have an **ACOLITE EMIT Level-2 Water NetCDF** (`*_L2W.nc`), install the inference package from this repository:

```bash
python -m pip install "git+https://github.com/bingqing-liu/Coastal-Water-Quality.git"
```

```python
from coastal_water_quality import predict_emit_water_quality

products = predict_emit_water_quality("scene_L2W.nc")
print(products[["chla", "tss", "acdom"]])
```

The returned `xarray.Dataset` includes chlorophyll-a, TSS, and aCDOM(440) on the native swath with 2-D latitude/longitude coordinates and units. To retain the NetCDF and NumPy files, pass `output_dir="new-output-folder"`. The API does not download data, run ACOLITE, train a model, or plot figures. For the complete workflow and RGB overlays, use the [EMIT tutorial](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html).

To run only one model, use the corresponding function. Each returns an `xarray.DataArray` with the same latitude and longitude coordinates.

```python
from coastal_water_quality import predict_emit_chla, predict_emit_tss, predict_emit_acdom

chla = predict_emit_chla("scene_L2W.nc")
tss = predict_emit_tss("scene_L2W.nc")
acdom = predict_emit_acdom("scene_L2W.nc")
```
