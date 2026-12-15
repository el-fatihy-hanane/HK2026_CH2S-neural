"""One UTC day per training file. Production training never consults the public test."""
from cleaning import clean, np, pd
from features import features
from detection import fit, SEED
from pathlib import Path
import argparse
import gc
import json
import time
import joblib

ROOT=Path(__file__).resolve().parent


def sample(d, x, rng):
    y = d.target.fillna("ignore").to_numpy(dtype=str)
    keep = (y!="ignore") & ((y!="benign") | (rng.random(len(d))<.045))
    return x.to_numpy(dtype="float32")[keep], y[keep]


def learn(parts, names, quick=False):
    x = np.concatenate([pair[0] for pair in parts])
    y = np.concatenate([pair[1] for pair in parts])
    weights = np.where(y=="benign",1/.045,1.)
    return fit(x,y,names,weights,quick)


def run(data, cache=None):
    start = time.perf_counter()
    parts, reports = [], {}
    rng = np.random.default_rng(SEED)
    files = sorted((data/"train").glob("*.parquet"))
    if not files: raise ValueError("Aucun fichier dans train/")
    if cache: cache.mkdir(parents=True,exist_ok=True)
    for i,path in enumerate(files):
        d, quality = clean(path)
        x = features(d)
        names = list(x)
        parts.append(sample(d,x,rng))
        reports[path.stem]=quality
        if cache:
            if i in (9,13,17):
                joblib.dump(learn(parts[:-1],names),cache/f"fold{i}.joblib",compress=2)
            if i>=9:
                x.to_parquet(cache/f"x{i}.parquet",index=False)
                d[["event_id","target","campaign_id","family","ts","ip","user","type","dst_host","endpoint"]].to_parquet(cache/f"d{i}.parquet",index=False)
            if i==16:
                joblib.dump((parts,names),cache/"train17.joblib",compress=2)
        print(path.stem, len(d), len(parts[-1][1]), round(time.perf_counter()-start,1),flush=True)
        del d,x
        gc.collect()
    model=learn(parts,names)
    model["training_quality"]=reports
    joblib.dump(model,ROOT/"model.joblib",compress=3)
    print("train_seconds",round(time.perf_counter()-start,3),flush=True)


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    cli.add_argument("--data",type=Path,required=True)
    cli.add_argument("--cache-validation",type=Path)
    args=cli.parse_args()
    run(args.data,args.cache_validation)
