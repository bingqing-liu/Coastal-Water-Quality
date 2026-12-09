# PACE water-quality inference

The PACE OCI inference implementation and pretrained models live in [workflow/](workflow/). The [PACE tutorial notebook](../book/pace-water-quality.ipynb) stays beside the EMIT tutorial. That notebook currently shows previously generated results.

PACE and EMIT use the same Coastal Water Quality Python package. With a HyperCoast version that provides the PACE API, install the backend the same way as for EMIT:

`python -m pip install "git+https://github.com/bingqing-liu/Coastal-Water-Quality.git"`

The package includes the three pretrained checkpoints, TSS and aCDOM scaling parameters, and model-band and architecture settings. There is no separate download or model-directory setting for the bundled models. Training materials and full satellite granules are not included. A small, runnable [2024-08-06 PACE L2 AOP Rrs subset](../assets/pace-sample-20240806/) is provided for testing without downloading the full scene.

Run the retrieval on a local NASA PACE OCI L2 AOP Rrs NetCDF file. SFREFL is for the RGB backdrop, not an input to inference. No additional ACOLITE step is needed. For example:

```python
import hypercoast

products = hypercoast.predict_pace_water_quality(
    "PACE_OCI.20240806T185711.L2.OC_AOP.V3_2.nc"
)
```

The result contains Chl-a, TSS, and aCDOM(440) on the original swath. The functions preserve the model's original Rrs screening rule; they do not apply an additional NASA quality mask.
