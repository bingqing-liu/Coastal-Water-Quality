"""Run the tested EMIT water-quality ACOLITE preprocessing template."""
import argparse
import os
import subprocess
from pathlib import Path


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("radiance", type=Path, help="EMIT L1B RAD NetCDF file")
    parser.add_argument("--acolite", type=Path, required=True, help="ACOLITE executable")
    parser.add_argument("--output", type=Path, required=True, help="New output directory")
    parser.add_argument("--settings", type=Path, default=Path(__file__).with_name("acolite_settings.txt"),
                        help="ACOLITE settings template (default: repository aquatic template)")
    args = parser.parse_args()
    rad = args.radiance.resolve()
    executable = args.acolite.resolve()
    out = args.output.resolve()
    if not rad.is_file() or not rad.name.startswith("EMIT_L1B_RAD_") or rad.suffix != ".nc":
        parser.error("Supply an existing EMIT_L1B_RAD_*.nc file")
    obs = rad.with_name(rad.name.replace("EMIT_L1B_RAD_", "EMIT_L1B_OBS_", 1))
    if not obs.is_file():
        parser.error(f"Matching observation file not found: {obs.name}")
    if not executable.is_file():
        parser.error("--acolite must point to the executable, not its directory")
    if out.exists():
        parser.error("--output must be a new directory to avoid replacing earlier results")
    if not args.settings.is_file():
        parser.error(f"Settings template not found: {args.settings}")
    template = args.settings.read_text(encoding="utf-8")
    out.mkdir(parents=True)
    settings = out / "run_settings.txt"
    settings.write_text(f"inputfile={rad}\noutput={out}\n{template}", encoding="utf-8")
    env = os.environ.copy()
    for key in list(env):
        if key.startswith(("CONDA", "GDAL", "PROJ", "PYTHON", "QT", "TCL", "TK")):
            env.pop(key, None)
    if os.name == "nt":
        windows = Path(env.get("SYSTEMROOT", r"C:\Windows"))
        env["PATH"] = os.pathsep.join((str(windows / "System32"), str(windows)))
    subprocess.run(
        [str(executable), "--cli", "--settings", str(settings)],
        cwd=executable.parent,
        env=env,
        check=True,
    )
    products = sorted(out.glob("*_L2W.nc"))
    if not products:
        raise RuntimeError(f"ACOLITE did not produce an L2W file in {out}")
    for product in products:
        print(product)


if __name__ == "__main__":
    main()
