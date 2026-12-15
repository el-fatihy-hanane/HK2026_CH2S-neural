"""Offline inference. One output row per event and a daily analyst budget."""
from cleaning import clean, np, pd
from features import features
from prioritization import prioritize
from explainability import explain
from detection import classify
from pathlib import Path
import argparse
import json
import joblib
import gc
import time


def daily(d,bundle,explanations=True):
    d=d.reset_index(drop=True)
    frame=features(d)
    if list(frame)!=bundle["names"]:
        raise ValueError("Schéma du modèle incompatible")
    x=frame.to_numpy(dtype="float32")
    score,fam,novel=classify(x,bundle)
    priority=prioritize(d,score,fam)
    order=np.lexsort((d.event_id.to_numpy(str),-priority))
    chosen=order[priority[order]>=0][:250]
    alerts=explain(d,x,score,fam,priority,bundle,chosen) if explanations else []
    return pd.DataFrame(dict(event_id=d.event_id,score=score,family=fam,priority=priority)),alerts


def run(source,output,explain_path,quality_path,model=None):
    start=time.perf_counter()
    bundle=joblib.load(model or Path(__file__).with_name("model.joblib"))
    d,q=clean(source)
    q["jours"]={}
    alerts=[]
    output.parent.mkdir(parents=True,exist_ok=True)
    for j,(day,rows) in enumerate(d.groupby("day",dropna=False,sort=True)):
        pred,reasons=daily(rows,bundle,explain_path is not None)
        pred.to_csv(output,index=False,header=j==0,mode="w" if j==0 else "a")
        alerts.extend(reasons)
        date=str(day.date()) if pd.notna(day) else "sans_date"
        q["jours"][date]=dict(total=len(rows),suspects=int((pred.family!="benign").sum()),
            inconnus=int((pred.family=="unknown").sum()),budget=len(reasons),
            duree_mediane_ms=float(rows.ms.median()) if rows.ms.notna().any() else None)
        print(date,len(rows),len(reasons),round(time.perf_counter()-start,2),flush=True)
        del pred
        gc.collect()
    for path in (explain_path,quality_path):
        if path: path.parent.mkdir(parents=True,exist_ok=True)
    if explain_path:
        explain_path.write_text("".join(json.dumps(a,ensure_ascii=False,allow_nan=False)+"\n" for a in alerts),encoding="utf8")
    if quality_path:
        quality_path.write_text(json.dumps(q,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf8")


if __name__=="__main__":
    cli=argparse.ArgumentParser()
    for flag in ("input","output","explain","quality"):
        cli.add_argument("--"+flag,type=Path,required=flag in ("input","output"))
    args=cli.parse_args()
    run(args.input,args.output,args.explain,args.quality)
