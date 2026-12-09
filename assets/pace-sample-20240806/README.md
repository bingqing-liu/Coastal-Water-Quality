# PACE OCI L2 AOP Rrs example

`PACE_20240806_sample_L2_AOP_Rrs.nc` is a **96 by 128 pixel subset** of NASA PACE OCI
`PACE_OCI.20240806T185711.L2.OC_AOP.V3_2.nc`, acquired 2024-08-06 at 18:57:11 UTC. It is centered at
approximately 28.908 degrees north, 89.978 degrees west
in the northern Gulf.

The example retains Rrs at all original wavelengths, the native navigation
coordinates, and NASA Level-2 quality flags. Values were copied without
regridding or performing another atmospheric correction. It is not a NASA
whole granule or an SFREFL RGB product.

With a HyperCoast version that includes the PACE prediction API and the
Coastal Water Quality inference package installed, pass this file to
`hypercoast.predict_pace_water_quality(...)` to try all three models without
downloading the full granule. Use the [PACE tutorial](../../book/pace-water-quality.ipynb)
for the separate full-scene download workflow.
