"""Download the pinned upstream ACOLITE executable on a Linux Colab runtime."""

import hashlib
from pathlib import Path
import platform
import tarfile
import tempfile
from urllib.request import urlretrieve

_VERSION = "20251013.0"
_ARCHIVE = f"acolite_py_linux_{_VERSION}.tar.gz"
_URL = f"https://github.com/acolite/acolite/releases/download/{_VERSION}/{_ARCHIVE}"
_SHA256 = "98068f8d4702b66146d98ef61076b2b3b2745339d2380b2389ecfc0eb5d665ae"


def install_acolite(directory):
    """Locate or install the release under a dedicated, versioned directory."""
    if platform.system() != "Linux" or platform.machine() not in ("x86_64", "AMD64"):
        raise RuntimeError("This ACOLITE package requires a Linux x86-64 runtime.")
    directory = Path(directory).resolve()
    release = directory / _VERSION
    if release.is_dir():
        return _executable(release)

    directory.mkdir(parents=True, exist_ok=True)
    print(f"Downloading ACOLITE {_VERSION} (about 177 MB)...", flush=True)
    # Only move a verified, complete install into the versioned directory.
    with tempfile.TemporaryDirectory(dir=directory) as tmp:
        archive = Path(tmp) / _ARCHIVE
        urlretrieve(_URL, archive)
        with archive.open("rb") as stream:
            if hashlib.file_digest(stream, "sha256").hexdigest() != _SHA256:
                raise RuntimeError("The ACOLITE release did not match its SHA-256 digest.")
        extracted = Path(tmp) / "extracted"
        with tarfile.open(archive, "r:gz") as bundle:
            bundle.extractall(extracted, filter="data")
        _executable(extracted)
        extracted.rename(release)
    return _executable(release)


def _executable(directory):
    binary = directory / "acolite_py_linux" / "dist" / "acolite" / "acolite"
    if not binary.is_file():
        raise RuntimeError(f"ACOLITE executable not found in {directory}.")
    return binary
