# EMIT water-quality inference

An inference-only release for the Coastal Water Quality project. The bundle contains three pretrained water-quality products, fitted scalers, and the code to download an EMIT scene, run ACOLITE, estimate water quality, and export maps. It does not contain training data, training scripts, optimizer state, or a training recipe.

See the [step-by-step guide](../../book/emit-water-quality.md) for prerequisites and a one-command example. ACOLITE is installed separately. The model files are bundled, and their SHA-256 hashes are in `SHA256SUMS`. The runtime loads the supplied fitted scaler files; do not replace them with archives from untrusted sources.

The inference components are adapted from the public EMIT workflow snapshot at [`giswqs/EMIT-Water-Quality@5b35813`](https://github.com/giswqs/EMIT-Water-Quality/tree/5b35813), using the lab's released pretrained parameters and the ACOLITE settings tested on the October 6, 2024 scene. No external publication automation is included.
