# EMIT water-quality inference

An inference-only release for the Coastal Water Quality project. The bundle contains three pretrained water-quality products, fitted scalers, and the code to download an EMIT scene, run ACOLITE, estimate water quality, and export maps. It does not contain training data, training scripts, optimizer state, or a training recipe.

See the [step-by-step guide](../../book/emit-water-quality.md) for prerequisites and a one-command example. ACOLITE is installed separately. The model files are bundled, and their SHA-256 hashes are in `SHA256SUMS`. The runtime loads the supplied fitted scaler files; do not replace them with archives from untrusted sources.
