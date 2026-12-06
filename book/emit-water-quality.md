# EMIT water quality: step by step

Use this workflow to estimate chlorophyll-a (Chl-a), total suspended solids (TSS), and colored dissolved organic matter absorption at 440 nm (aCDOM₄₄₀) from EMIT imagery. The tested example is the October 6, 2024, 15:17 UTC coastal Texas scene.

## 1. Download a matching scene

From [NASA Earthdata Search](https://search.earthdata.nasa.gov/), download the EMIT Level 1B radiance (`EMIT_L1B_RAD`) and observation (`EMIT_L1B_OBS`) NetCDF files for the same granule. Keep them in the same folder. For the example, both names share `20241006T151732_2428010_015`. The NASA Level 2A product is optional for a background image; it does not replace the L1B input for ACOLITE.

## 2. Run atmospheric correction

Use [ACOLITE 20251013.0](https://github.com/acolite/acolite/releases/tag/20251013.0), the release used for the tested scene. Download this repository and, from its root, run the preprocessing script with your own input, ACOLITE executable, and a new output directory:

```bash
python emit/preprocess.py "/path/to/EMIT_L1B_RAD_001_20241006T151732_2428010_015.nc" --acolite "/path/to/acolite" --output "/path/to/new-output"
```

On Windows, point `--acolite` to `acolite.exe`. The script records the run settings and checks that ACOLITE produced an `*_L2W.nc` file. This is the aquatic remote-sensing reflectance (Rrs) input to the retrieval.

The tested template uses Dark Spectrum Fitting and applies a **1600 nm SWIR brightness mask at 0.10** (the actual band was 1603 nm for this granule). It screens negative reflectance over **420–730 nm**. These are the settings tested for this example, not recommended thresholds for all scenes.

## 3. Predict the three water-quality products

Use the L2W Rrs with the corresponding trained MoE-VAE checkpoints and scalers. Apply the wavelength selection, input scaling, and inverse output transforms for each product. Keep the native geolocation and leave masked pixels as NoData. The public preprocessing script does not run the model, and this page does not distribute its weights.

## 4. Map and check the outputs

- **Chl-a:** mg m⁻³; example display range 0–30.
- **TSS:** g m⁻³; example display range 0–30.
- **aCDOM₄₄₀:** m⁻¹; example display range approximately 0.213–0.8.

Use fixed color limits when comparing runs. Treat pixels beyond those limits as saturated on the map, not as measured values. To diagnose a difference between two runs, compare coverage first, then compare Rrs and predictions for pixels that both runs retained.

[Preprocessing source and settings on GitHub](https://github.com/bingqing-liu/Coastal-Water-Quality/tree/main/emit)
