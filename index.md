# Coastal Water Quality

## AI-Enabled Hyperspectral and Multispectral Remote Sensing for Aquatic Ecosystems

Coastal Water Quality integrates satellite remote sensing, aquatic optics, field-based bio-optical measurements, and artificial intelligence (AI) to monitor water quality and characterize aquatic ecosystems across inland, estuarine, and coastal waters. We develop transferable algorithms using NASA’s hyperspectral EMIT and PACE observations and multispectral Sentinel-2 MSI observations.

[Start the EMIT water-quality tutorial](book/emit-water-quality.md) · [Start the PACE water-quality tutorial](book/pace-water-quality.ipynb) · [Start the Sentinel-2 MSI water-quality tutorial](book/sentinel-2-water-quality.ipynb) · [Get the inference code and pretrained models](https://github.com/bingqing-liu/Coastal-Water-Quality/tree/main/emit/workflow)

**NASA missions:** [EMIT](https://earth.jpl.nasa.gov/emit/) · [PACE](https://pace.gsfc.nasa.gov/)

**Software used in the EMIT and PACE tutorials:** [HyperCoast](https://hypercoast.org/)

```{image} assets/hypercoast-project-logo.png
:alt: HyperCoast open-source Python project logo
:width: 180px
:target: https://hypercoast.org/```

## EMIT Quick Start

1. Download the EMIT Level-1B radiance and observation files with HyperCoast.
2. Apply ACOLITE atmospheric correction.
3. Inspect the Rrs spectrum and run the pretrained models.

- [Read the step-by-step tutorial](book/emit-water-quality.md)
- [View the Jupyter notebook on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/blob/main/book/emit-water-quality.ipynb)
- [Open the notebook in Colab](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/emit-water-quality.ipynb)

## PACE Quick Start

1. Download the matched PACE OCI Level-2 OC_AOP and SFREFL files with HyperCoast.
2. Inspect AOP Rrs spectra. Use SFREFL for the RGB backdrop; no ACOLITE correction is needed.
3. View the published water-quality maps and export the three products as one NetCDF.

- [Read the step-by-step tutorial](book/pace-water-quality.ipynb)
- [View the Jupyter notebook on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/blob/main/book/pace-water-quality.ipynb)
- [Open the notebook in Colab](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/pace-water-quality.ipynb)

## Sentinel-2 Quick Start

1. Download the Lake Pontchartrain Sentinel-2 Level-1C scene from Copernicus Data Space.
2. Apply ACOLITE RAdCor atmospheric correction.
3. Inspect the corrected Rrs spectrum, run the pretrained models, and save the Chl-a, TSS, and aCDOM(440) maps as one NetCDF.

- [Read the step-by-step tutorial](book/sentinel-2-water-quality.ipynb)
- [View the Jupyter notebook on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/blob/main/book/sentinel-2-water-quality.ipynb)

## Research Scope

We use **EMIT (Earth Surface Mineral Dust Source Investigation)**, **PACE (Plankton, Aerosol, Cloud, ocean Ecosystem)**, and **Sentinel-2 MSI (MultiSpectral Instrument)** to link satellite observations to aquatic ecosystem processes across spatial and temporal scales. Our retrieval targets include:

- **Chlorophyll-a (Chl-a):** A proxy for phytoplankton biomass.
- **Total suspended solids (TSS):** The concentration of suspended particulate matter.
- **Colored dissolved organic matter absorption (aCDOM):** Light absorption by colored dissolved organic matter, retrieved at 440 nm in the current EMIT workflow.
- **Phycocyanin (PC):** A pigment-based indicator of cyanobacteria. PC is part of the research scope and is not an output of the current release.

## Current Implementation and Upcoming Releases

### EMIT Water Quality

The public EMIT workflow uses pretrained models to retrieve Chl-a, TSS, and aCDOM(440) in optically complex waters. This work is part of the **NASA EMIT Science Team effort**, supported by NASA Grant **80NSSC24K0865**, and advances aquatic applications of spaceborne imaging spectroscopy.

**Use EMIT water-quality models in HyperCoast.** [HyperCoast v0.28.1](https://github.com/opengeos/HyperCoast/releases/tag/v0.28.1) adds Python functions for Chl-a, TSS, and aCDOM(440). The functions take an ACOLITE-corrected EMIT Level-2 Water NetCDF (`*_L2W.nc`) and use the pretrained models distributed with Coastal Water Quality. The [step-by-step EMIT tutorial](book/emit-water-quality.md) shows how to download a scene, run atmospheric correction, inspect spectra, and overlay the predictions on RGB.

Mission website: [NASA EMIT](https://earth.jpl.nasa.gov/emit/)

### PACE Water Quality

The [PACE water-quality tutorial](book/pace-water-quality.ipynb) shows how to download paired Level-2 AOP and SFREFL granules, inspect spectra, view the Chl-a, TSS, and aCDOM example maps, and export the published example to NetCDF. The pretrained PACE inference package is not part of this preview.

This work is part of the **NASA PACE Science and Applications Team (SAT-3)** effort, supported by NASA Grant **80NSSC24K1415**. We use PACE’s hyperspectral ocean-color observations to characterize diverse aquatic environments and develop algorithms that can transfer across missions.

Mission website: [NASA PACE](https://pace.oceansciences.org/)

### Sentinel-2 MSI Water Quality

[Sentinel-2 MSI water-quality notebook](book/sentinel-2-water-quality.ipynb): download Sentinel-2 Level-1C from Copernicus, correct it with ACOLITE RAdCor, and use the lab’s MSI models to retrieve Chl-a, TSS, and CDOM absorption at 440 nm from the September 28, 2024 Lake Pontchartrain scene.

The notebook includes a rendered preview and the inference helpers are bundled here. It uses the [pinned pretrained models and scalers](https://github.com/bingqing-liu/S2-Water-Quality/tree/76baa0251594d284fad2160548949524573ee10e/model). The example is not independent field validation.

Mission website: [Copernicus Sentinel-2 (ESA)](https://www.esa.int/Applications/Observing_the_Earth/Copernicus/Sentinel-2)

## Research Objectives

- Advance AI-enabled hyperspectral and multispectral water-quality retrievals.
- Develop globally applicable, transferable bio-optical algorithms.
- Combine the complementary spatial and spectral capabilities of different missions.
- Support long-term water-quality monitoring and aquatic ecosystem assessment.
- Promote open science through accessible algorithms, reproducible workflows, and satellite-derived products.

## Selected Publications

### Satellite Applications

- **EMIT:** Li, J., Liu, B., Bai, X., D’Sa, E. J., Yuan, X., Martins, V. S., Grunert, B. K., & Luis, K. (2026). NASA’s EMIT hyperspectral observations of phytoplankton ecology in estuarine waters. *International Journal of Applied Earth Observation and Geoinformation, 151*, 105392. [10.1016/j.jag.2026.105392](https://doi.org/10.1016/j.jag.2026.105392)
- **PACE-OCI:** Bai, X., Liu, B., Li, J., Xiong, Y., D’Sa, E. J., Baustian, M. M., Zhang, X., Grunert, B. K., Emeghiebo, C. O., Glasspie, C., & Yuan, X. (2026). Hyperspectral retrieval of phytoplankton absorption and community composition from NASA’s PACE-OCI in estuarine–coastal waters using a hybrid framework combining mixture-of-experts and variational autoencoder. *Remote Sensing of Environment, 337*, 115327. [10.1016/j.rse.2026.115327](https://doi.org/10.1016/j.rse.2026.115327)
- **Sentinel-2 MSI and PACE-OCI:** Shrestha, S., Liu, B., Li, J., Huang, W., Baustian, M. M., D’Sa, E. J., Bargu, S., Messina, F., Georgiou, I. Y., Kumar, A., Freeman, A., & Mize, S. (2026). Phytoplankton biomass dynamics in wet (2019) and dry (2023) years in Lake Pontchartrain estuary, Louisiana from Sentinel 2-MSI and PACE-OCI observations. *Science of the Total Environment, 1011*, 181126. [10.1016/j.scitotenv.2025.181126](https://doi.org/10.1016/j.scitotenv.2025.181126)

### Hyperspectral Retrieval Methods

- Wang, W., Liu, B., Gao, S., Li, J., Zhou, Y., Zhang, S., & Ding, Z. (2025). PhA-MOE: Enhancing hyperspectral retrievals for phytoplankton absorption using mixture-of-experts. *Remote Sensing, 17*(12), 2103. [10.3390/rs17122103](https://doi.org/10.3390/rs17122103)
- Lou, J., Liu, B., Xiong, Y., Zhang, X., & Yuan, X. (2025). Variational Autoencoder Framework for Hyperspectral Retrievals (Hyper-VAE) of Phytoplankton Absorption and Chlorophyll a in Coastal Waters for NASA’s EMIT and PACE Missions. *IEEE Transactions on Geoscience and Remote Sensing, 63*, 1–16, Article 4206316. [10.1109/TGRS.2025.3566417](https://doi.org/10.1109/TGRS.2025.3566417)

## Acknowledgments

We thank the NASA EMIT and PACE Science Teams, our research collaborators, and the satellite mission teams that provide open-access Earth observation data.

This project is maintained by the **HyperCoast Lab at Florida State University (FSU)**. Visit the [HyperCoast Lab website](https://bingqingliu.com).
