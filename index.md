# Coastal Water Quality

## AI-Enabled Hyperspectral and Multispectral Remote Sensing for Aquatic Ecosystems

Coastal Water Quality integrates satellite remote sensing, aquatic optics, field-based bio-optical measurements, and artificial intelligence (AI) to monitor water quality and characterize aquatic ecosystems across inland, estuarine, and coastal waters. We develop transferable algorithms using NASA’s hyperspectral EMIT and PACE observations and multispectral Sentinel-2 MSI observations.

[Start the EMIT water-quality tutorial](book/emit-water-quality.ipynb) · [Start the PACE water-quality tutorial](book/pace-water-quality.ipynb) · [Start the Sentinel-2 MSI water-quality tutorial](book/sentinel-2-water-quality.ipynb)

**Satellite missions:** [NASA EMIT](https://earth.jpl.nasa.gov/emit/) · [NASA PACE](https://pace.gsfc.nasa.gov/) · [Copernicus Sentinel-2 (ESA)](https://www.esa.int/Applications/Observing_the_Earth/Copernicus/Sentinel-2)

**Software used in the tutorials:** [HyperCoast](https://hypercoast.org/)

```{image} assets/hypercoast-project-logo.png
:alt: HyperCoast open-source Python project logo
:width: 180px
:target: https://hypercoast.org/
```

```{image} assets/marine-optics-ocean-color.png
:alt: Marine optics diagram showing how light reflects, scatters, and is absorbed in clear and turbid water
:width: 680px
```

## EMIT Quick Start

**Released.** Uses [HyperCoast 0.29.0](https://pypi.org/project/HyperCoast/0.29.0/).

1. Enter an EMIT Level-1B scene name and download the matching NASA RAD and OBS files with HyperCoast.
2. Correct the scene with ACOLITE, then inspect L2W Rrs (sr⁻¹) with the interactive map or at a known location.
3. Run the pretrained models, apply the optional 10 m water mask, and plot the results over the matching L2R true-color image. Save all three products in one NetCDF.

**Try the paired coastal Texas sample:** The ZIP contains matching ACOLITE L2W, L2R RGB, and the 10 m land/water mask. No Earthdata login or ACOLITE correction is needed to run the sample.

- [Read the step-by-step tutorial](book/emit-water-quality.ipynb)
- [View the notebook on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/blob/main/book/emit-water-quality.ipynb)
- [Open the notebook in Colab](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/emit-water-quality.ipynb)

## PACE OCI Quick Start

**Preview.** Inference has merged upstream but is not in HyperCoast 0.29.0. The notebook installs the tested preview build.

1. Download the matching NASA Level-2 OC_AOP and SFREFL granules for the same overpass. No ACOLITE correction is needed.
2. Inspect OC_AOP Rrs (sr⁻¹) and run the pretrained models on it. SFREFL supplies the true-color background only.
3. Plot the estimates over that background and save the three products in one NetCDF. A paired sample ZIP lets you try the complete workflow without Earthdata login.

- [Read the step-by-step tutorial](book/pace-water-quality.ipynb)
- [View the notebook on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/blob/main/book/pace-water-quality.ipynb)
- [Open the notebook in Colab](https://colab.research.google.com/github/bingqing-liu/Coastal-Water-Quality/blob/main/book/pace-water-quality.ipynb)

## Sentinel-2 MSI Quick Start

**Preview.** The notebook installs a tested HyperCoast preview with [native Sentinel-2 models](https://github.com/opengeos/HyperCoast/pull/321) and interactive L2W maps.

1. Enter a Sentinel-2 Level-1C scene name and download it with HyperCoast from Copernicus Data Space.
2. Correct the scene with ACOLITE. Use L2W for Rrs (sr⁻¹) and inference, and L2R surface reflectance for the true-color background.
3. Run the three pretrained models, apply the optional 10 m water mask, and save all products in one NetCDF. The paired Lake Pontchartrain sample includes L2W, L2R RGB, and the mask.

- [Read the step-by-step tutorial](book/sentinel-2-water-quality.ipynb)
- [View the notebook on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/blob/main/book/sentinel-2-water-quality.ipynb)

## Research Scope

We use **EMIT (Earth Surface Mineral Dust Source Investigation)**, **PACE (Plankton, Aerosol, Cloud, ocean Ecosystem)**, and **Sentinel-2 MSI (MultiSpectral Instrument)** to link satellite observations to aquatic ecosystem processes across spatial and temporal scales. Our retrieval targets include:

- **Chlorophyll-a (Chl-a):** A proxy for phytoplankton biomass.
- **Total suspended solids (TSS):** The concentration of suspended particulate matter.
- **Colored dissolved organic matter absorption (aCDOM):** Light absorption by colored dissolved organic matter, retrieved at 440 nm in all three tutorials.
- **Phycocyanin (PC):** A pigment-based indicator of cyanobacteria. PC is part of the research scope and is not an output of the current release.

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

## Selected Publications

### Satellite Applications

- **EMIT:** Li, J., Liu, B., Bai, X., D’Sa, E. J., Yuan, X., Martins, V. S., Grunert, B. K., & Luis, K. (2026). NASA’s EMIT hyperspectral observations of phytoplankton ecology in estuarine waters. *International Journal of Applied Earth Observation and Geoinformation, 151*, 105392. [10.1016/j.jag.2026.105392](https://doi.org/10.1016/j.jag.2026.105392)
- **PACE-OCI:** Bai, X., Liu, B., Li, J., Xiong, Y., D’Sa, E. J., Baustian, M. M., Zhang, X., Grunert, B. K., Emeghiebo, C. O., Glasspie, C., & Yuan, X. (2026). Hyperspectral retrieval of phytoplankton absorption and community composition from NASA’s PACE-OCI in estuarine–coastal waters using a hybrid framework combining mixture-of-experts and variational autoencoder. *Remote Sensing of Environment, 337*, 115327. [10.1016/j.rse.2026.115327](https://doi.org/10.1016/j.rse.2026.115327)
- **Sentinel-2 MSI and PACE-OCI:** Shrestha, S., Liu, B., Li, J., Huang, W., Baustian, M. M., D’Sa, E. J., Bargu, S., Messina, F., Georgiou, I. Y., Kumar, A., Freeman, A., & Mize, S. (2026). Phytoplankton biomass dynamics in wet (2019) and dry (2023) years in Lake Pontchartrain estuary, Louisiana from Sentinel 2-MSI and PACE-OCI observations. *Science of the Total Environment, 1011*, 181126. [10.1016/j.scitotenv.2025.181126](https://doi.org/10.1016/j.scitotenv.2025.181126)
- **Hurricane impacts:** Li, J., Liu, B., Lou, J., Yuan, X., D’Sa, E. J., Baustian, M. M., La Peyre, M., Freeman, A., Martins, V. S., & Habib, E. (2026). Short-term estuarine phytoplankton dynamics in response to hurricanes along the Gulf Coast of America: A variational autoencoder (VAE) approach with satellite and bio-optical observations. *Journal of Geophysical Research: Oceans, 131*(3), e2025JC023274. [10.1029/2025JC023274](https://doi.org/10.1029/2025JC023274)

### Hyperspectral Retrieval Methods

- Wang, W., Liu, B., Gao, S., Li, J., Zhou, Y., Zhang, S., & Ding, Z. (2025). PhA-MOE: Enhancing hyperspectral retrievals for phytoplankton absorption using mixture-of-experts. *Remote Sensing, 17*(12), 2103. [10.3390/rs17122103](https://doi.org/10.3390/rs17122103)
- Lou, J., Liu, B., Xiong, Y., Zhang, X., & Yuan, X. (2025). Variational Autoencoder Framework for Hyperspectral Retrievals (Hyper-VAE) of Phytoplankton Absorption and Chlorophyll a in Coastal Waters for NASA’s EMIT and PACE Missions. *IEEE Transactions on Geoscience and Remote Sensing, 63*, 1–16, Article 4206316. [10.1109/TGRS.2025.3566417](https://doi.org/10.1109/TGRS.2025.3566417)

## Acknowledgments

We thank the NASA EMIT and PACE Science Teams, our research collaborators, and the satellite mission teams that provide open-access Earth observation data.

This project is maintained by the **HyperCoast Lab at Florida State University (FSU)**. Visit the [HyperCoast Lab website](https://bingqingliu.com).
