"""Témoin où seuls les noms de famille du kit déterminent la cible."""
from pathlib import Path
import sys
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),sys.argv[1]]
from cleaning import clean, FAMILIES, np
from detection import SEED
from features import features
from train import sample, learn
from predict import run
from valider import mesurer, famille_simple
import json, joblib

def compare(validation,out):
    out.mkdir(exist_ok=True,parents=True)
    parts=[]
    rng=np.random.default_rng(SEED)
    for path in sorted((validation/"train").glob("*.parquet")):
        d,_=clean(path)
        y=famille_simple(d.family)
        d["target"]=y.where(y.isin((*FAMILIES,"benign")),"ignore")
        x=features(d)
        names=list(x)
        parts.append(sample(d,x,rng))
        print(path.stem,flush=True)
        del d,x
    joblib.dump(learn(parts,names),out/"temoin.joblib",compress=3)
    del parts
    run(validation/"entree.parquet",out/"temoin.csv",None,None,out/"temoin.joblib")
    result=mesurer(validation,out/"temoin.csv")
    (out/"temoin.json").write_text(json.dumps(result,indent=2),encoding="utf8")
    print(result["map_familles_connues"],result["f1_macro"])

if __name__=="__main__":
    compare(Path(sys.argv[2]),Path(sys.argv[3]))
