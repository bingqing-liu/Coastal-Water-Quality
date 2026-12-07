# Coastal Water Quality

## AI-Enabled Hyperspectral and Multispectral Remote Sensing for Aquatic Ecosystems

Coastal Water Quality integrates satellite remote sensing, aquatic optics, field-based bio-optical measurements, and artificial intelligence (AI) to monitor water quality and characterize aquatic ecosystems across inland, estuarine, and coastal waters. We develop transferable algorithms using NASA’s hyperspectral EMIT and PACE observations and multispectral Sentinel-2 MSI observations.

## EMIT Quick Start

**New to the workflow? [Try the small L2W sample](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-sample.html).** No Earthdata login or ACOLITE installation is needed for the sample. The steps below are for running your own imagery.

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

- [Read the step-by-step tutorial online](https://bingqing-liu.github.io/Coastal-Water-Quality/book/emit-water-quality.html)
- [Preview the Jupyter notebook on GitHub](book/emit-water-quality.ipynb). To run it locally, use the download button on the notebook page and open the `.ipynb` in Jupyter.
- [Inference code and pretrained models](emit/workflow/)
- [Coastal Water Quality research website](https://bingqing-liu.github.io/Coastal-Water-Quality/)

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
