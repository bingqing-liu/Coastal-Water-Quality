# Coastal Water Quality

## AI-Enabled Hyperspectral and Multispectral Remote Sensing for Aquatic Ecosystems

Coastal Water Quality integrates satellite remote sensing, aquatic optics, field-based bio-optical measurements, and artificial intelligence (AI) to monitor water quality and characterize aquatic ecosystems across inland, estuarine, and coastal waters. We develop transferable algorithms using NASA’s hyperspectral EMIT and PACE observations and multispectral Sentinel-2 MSI observations.

## EMIT Quick Start

**Released.** Uses [HyperCoast 0.29.0](https://pypi.org/project/HyperCoast/0.29.0/).

1. Run the setup cell, then download the full preprocessed October 6, 2024 coastal Texas EMIT scene in the notebook. No Earthdata login or ACOLITE run is needed for the workshop example.
2. Use HyperCoast's interactive map to view 559 nm water reflectance and click a valid water pixel to inspect its Rrs spectrum.
3. Run the three pretrained models, compare the products with HyperCoast, and save chlorophyll-a, TSS, and CDOM with their latitude and longitude in one NetCDF.

To process a different scene, follow the optional Level-1B download and ACOLITE steps in the notebook.

- [Read the step-by-step tutorial](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html)
- [View the notebook on GitHub](book/emit-water-quality.ipynb)
- [Open the notebook in Colab](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/emit-water-quality.ipynb)

## PACE OCI Quick Start

**Preview.** Inference has merged upstream but is not in HyperCoast 0.29.0. The notebook installs the tested preview build.

1. Download the matching NASA Level-2 OC_AOP and SFREFL granules for the same overpass. No ACOLITE correction is needed.
2. Inspect OC_AOP Rrs (sr⁻¹) and run the pretrained models on it. SFREFL supplies the true-color background only.
3. Plot the estimates over that background and save the three products in one NetCDF. A paired sample ZIP lets you try the complete workflow without Earthdata login.

- [Read the step-by-step tutorial](https://bingqing-liu.github.io/Coastal-Water-Quality/book/pace-water-quality.html)
- [View the notebook on GitHub](book/pace-water-quality.ipynb)
- [Open the notebook in Colab](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/pace-water-quality.ipynb)

## Sentinel-2 MSI Quick Start

**Preview.** The notebook installs a tested HyperCoast preview with [native Sentinel-2 models](https://github.com/opengeos/HyperCoast/pull/321) and interactive L2W maps.

1. Enter a Sentinel-2 Level-1C scene name and download it with HyperCoast from Copernicus Data Space.
2. Correct the scene with ACOLITE. Use L2W for Rrs (sr⁻¹) and inference, and L2R surface reflectance for the true-color background.
3. Run the three pretrained models and save all products in one NetCDF. A paired Lake Pontchartrain sample skips the download and correction.

- [Read the step-by-step tutorial](https://bingqing-liu.github.io/Coastal-Water-Quality/book/sentinel-2-water-quality.html)
- [View the notebook on GitHub](book/sentinel-2-water-quality.ipynb)

## Research Scope

We use **EMIT (Earth Surface Mineral Dust Source Investigation)**, **PACE (Plankton, Aerosol, Cloud, ocean Ecosystem)**, and **Sentinel-2 MSI (MultiSpectral Instrument)** to link satellite observations to aquatic ecosystem processes across spatial and temporal scales. Our retrieval targets include:

- **Chlorophyll-a (Chl-a):** A proxy for phytoplankton biomass.
- **Total suspended solids (TSS):** The concentration of suspended particulate matter.
- **Colored dissolved organic matter absorption (aCDOM):** Light absorption by colored dissolved organic matter, retrieved at 440 nm in all three tutorials.
- **Phycocyanin (PC):** A pigment-based indicator of cyanobacteria. PC is part of the research scope and is not an output of the current release.

![PACE OCI chlorophyll-a map of the northern Gulf Coast with detailed coastal views](assets/pace-oci-chla-2025-01-16.png)

**What this shows:** PACE OCI mapped chlorophyll-a, an indicator of phytoplankton biomass, along the northern Gulf Coast on January 16, 2025. The colors show satellite-estimated concentrations on a 0–30 mg m⁻³ scale.

## Water-Quality Workflows

### EMIT Water Quality

The public EMIT workflow uses pretrained models to retrieve Chl-a, TSS, and aCDOM(440) in optically complex waters. This work is part of the **NASA EMIT Science Team effort**, supported by NASA Grant **80NSSC24K0865**, and advances aquatic applications of spaceborne imaging spectroscopy.

The released workflow uses [HyperCoast 0.29.0](https://pypi.org/project/HyperCoast/0.29.0/).

Mission website: [NASA EMIT](https://earth.jpl.nasa.gov/emit/)

### PACE Water Quality

The [PACE notebook](book/pace-water-quality.ipynb) runs pretrained models on OCI Level-2 OC_AOP Rrs. It overlays the three retrievals on same-overpass SFREFL true color and exports one NetCDF. New inference is available in the notebook's pinned preview; [PR #320](https://github.com/opengeos/HyperCoast/pull/320) is merged but is not part of the 0.29.0 release.

This work is part of the **NASA PACE Science and Applications Team (SAT-3)** effort, supported by NASA Grant **80NSSC24K1415**. We use PACE’s hyperspectral ocean-color observations to characterize diverse aquatic environments and develop algorithms that can transfer across missions.

Mission website: [NASA PACE](https://pace.oceansciences.org/)

### Sentinel-2 MSI Water Quality

The [Sentinel-2 MSI notebook](book/sentinel-2-water-quality.ipynb) uses the 28 September 2024 Lake Pontchartrain scene and a small paired ACOLITE sample. It shows a three-band L2W Rrs composite, single-band Rrs and native spectral clicks, followed by HyperCoast model predictions and NetCDF export. The notebook uses a tested HyperCoast preview for the interactive L2W workflow. Example maps are model estimates, not independent field validation.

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

Use [HyperCoast 0.29.0](https://pypi.org/project/HyperCoast/0.29.0/) for EMIT. HyperCoast retrieves and verifies the pretrained weights and fitted scalers on first use.

```bash
python -m pip install "hypercoast[ml,legacy]==0.29.0"
```

```python
import hypercoast

l2w = "scene_L2W.nc"
chla = hypercoast.predict_emit_chla(l2w)
tss = hypercoast.predict_emit_tss(l2w)
acdom = hypercoast.predict_emit_acdom(l2w)
```

Use the `*_L2W.nc` output from ACOLITE, not NASA's EMIT Level-2A surface reflectance. HyperCoast calls the pretrained models; it does not perform atmospheric correction during inference.

Each function returns an `xarray.DataArray` with units and 2-D coordinates on the native EMIT grid. The notebook saves all three layers in one NetCDF.

For the complete workflow, including scene download, atmospheric correction, and RGB overlays, see the [step-by-step EMIT tutorial](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html).
