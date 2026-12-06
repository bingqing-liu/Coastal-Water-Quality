"""Run the EMIT workflow for one granule, from download to water-quality maps."""
import argparse
from pathlib import Path
import re
import sys
import os
import subprocess

parser = argparse.ArgumentParser(description=__doc__)
src = parser.add_mutually_exclusive_group(required=True)
src.add_argument("--granule", help="NASA EMIT granule ID without the .nc extension")
src.add_argument("--rad", type=Path, help="Local RAD NetCDF; matching OBS must be adjacent")
src.add_argument("--l2w", type=Path, help="Resume from an existing ACOLITE L2W for this template")
parser.add_argument("--output", required=True, type=Path, help="New output folder")
parser.add_argument("--model-dir", type=Path, default=Path(__file__).parent / "model")
parser.add_argument("--acolite-dir", type=Path, help="Directory containing installed ACOLITE")
args = parser.parse_args()
out = args.output.resolve()
modeldir = args.model_dir.resolve()
if out.exists():
    parser.error("--output must be new")
needed = [modeldir/"Chl-a"/"best_model_minloss.pth"]
for name in ("TSS", "aCDOM440"):
    needed += [modeldir/name/f for f in ("best_model_minloss.pth", "scaler.pt", "scalers_Rrs_real.pkl")]
for f in needed:
    if not f.is_file():
        parser.error(f"Missing trusted, compatible model artifact: {f}")
if args.granule and not re.fullmatch(r"EMIT_L1B_RAD_\d{3}_\d{8}T\d{6}_\d+_\d+", args.granule):
    parser.error("Expected a full EMIT_L1B_RAD granule ID")
import numpy as np
import netCDF4 as nc
import torch
import inference_runtime as ep
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
out.mkdir(parents=True, exist_ok=False)
if args.granule:
    import earthaccess
    auth = earthaccess.login()
    if not auth.authenticated:
        raise RuntimeError("Sign in to NASA Earthdata before downloading")
    query = earthaccess.search_data(short_name="EMITL1BRAD", granule_name=args.granule, count=3)
    if not query:
        raise RuntimeError("No matching EMIT granule")
    folder = out / "input"
    folder.mkdir()
    earthaccess.download(query, str(folder))
    rad = folder / (args.granule + ".nc")
else:
    rad = args.rad.resolve() if args.rad else None
if args.l2w:
    l2 = args.l2w.resolve()
else:
    if not rad.is_file():
        raise FileNotFoundError(rad)
    obs = rad.with_name(rad.name.replace("EMIT_L1B_RAD_", "EMIT_L1B_OBS_", 1))
    if obs == rad or not obs.is_file():
        raise FileNotFoundError("The matching EMIT L1B OBS file must be beside the RAD file")
    if args.acolite_dir is None:
        parser.error("--acolite-dir is required for RAD preprocessing")
    base = args.acolite_dir.resolve()
    name = "acolite.exe" if os.name == "nt" else "acolite"
    candidates = [base / "dist" / "acolite" / name, base / name]
    executable = next((x for x in candidates if x.is_file()), None)
    if executable is None:
        raise FileNotFoundError(f"ACOLITE executable not found in {base}")
    intermediate = out / "L2"
    subprocess.run([sys.executable, str(Path(__file__).resolve().parents[1] / "preprocess.py"),
                    str(rad), "--acolite", str(executable), "--output", str(intermediate)],
                   check=True)
    l2 = next(intermediate.glob("*_L2W.nc"))
torch.set_num_threads(4)
models = ep.load_models(modeldir, torch.device("cpu"))
keys = ("chla","tss","acdom")
def f(n,k): return np.ma.filled(n[k][:].astype(np.float32),np.nan)
with nc.Dataset(l2) as n:
    lat,lon=f(n,"lat"),f(n,"lon")
    wave_names=[k for k in n.variables if k.startswith('Rrs_')]
    getbands=lambda w: min(wave_names,key=lambda k:abs(int(k.split('_')[1])-w))
    arrays={}
    for key,modelkey in zip(keys,('chla','tss','acdom440')):
        bands=list(dict.fromkeys(getbands(w) for w in ep.PRODUCT_BANDS[modelkey]))
        assert len(bands)==len(ep.PRODUCT_BANDS[modelkey])
        cfg=models[modelkey]; pred=np.full(lat.shape,np.nan,dtype=np.float32)
        for start in range(0,lat.shape[0],128):
            sl=slice(start,start+128)
            cube=np.stack([np.ma.filled(n[k][sl,:].astype(np.float32),np.nan) for k in bands],axis=-1)
            ix=[bands.index(getbands(w)) for w in (440,559)]
            ok=np.isfinite(cube).all(axis=-1)&(cube[...,ix[0]]<=cube[...,ix[1]])
            spectra=cube[ok]
            if len(spectra)==0: continue
            if key=='chla':
                lowest=spectra.min(axis=1,keepdims=True)
                span=spectra.max(axis=1,keepdims=True)-lowest
                scale=9/np.where(span<10*np.finfo(np.float32).eps,1,span)
                spectra=spectra*scale+(1-lowest*scale)
            else:
                spectra=cfg['scaler_Rrs'].transform(torch.from_numpy(spectra)).numpy()
            results=[]
            with torch.inference_mode():
                for batch in torch.from_numpy(spectra).split(1024 if key=='chla' else 2048):
                    z=cfg['model'](batch)['pred_y'].cpu()
                    if key=='chla': z=(10**z.numpy())-1
                    else:
                        sc=cfg['scaler_dict'];z=sc['log'].inverse_transform(sc['robust'].inverse_transform(z)).numpy()
                    results.append(z.reshape(-1))
            pred[sl][ok]=np.concatenate(results)
        arrays[key]=pred

np.savez_compressed(out/"predictions.npz",lat=lat,lon=lon,**arrays)
ep.save_products_to_nc({"latitude":lat,"longitude":lon,"chla":arrays["chla"],"tss":arrays["tss"],"acdom440":arrays["acdom"]},str(out/"predictions.nc"))
labels = ("Chlorophyll-a (mg m$^{-3}$)", "Total suspended solids (g m$^{-3}$)", "CDOM absorption at 440 nm (m$^{-1}$)")
clims = ((0,30),(0,30),(.21275,.8))
for k,title,lim in zip(keys,labels,clims):
    a=arrays[k]
    ok=np.isfinite(a)&np.isfinite(lon)&np.isfinite(lat)
    if not ok.any():
        raise RuntimeError(f"No valid retrieval pixels for {k}")
    fig,ax=plt.subplots(figsize=(8,7),layout="constrained")
    points=ax.scatter(lon[ok],lat[ok],c=a[ok],s=0.55,lw=0,cmap="jet",vmin=lim[0],vmax=lim[1])
    ax.set_title(title);ax.set_xlabel("Longitude");ax.set_ylabel("Latitude")
    ax.set_aspect(1/np.cos(np.deg2rad(np.nanmean(lat[ok]))))
    fig.colorbar(points,ax=ax,orientation="horizontal",extend="max")
    fig.savefig(out/(k+".png"),dpi=180,facecolor="white")
    plt.close(fig)
    print(f"{k}: {ok.sum()} valid model pixels",flush=True)
print(out,flush=True)
