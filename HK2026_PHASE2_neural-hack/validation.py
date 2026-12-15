"""Offline research protocol. All intermediate files belong outside the submission."""
from cleaning import clean, FAMILIES, np, pd
from detection import fit, classify, SEED
from features import features
from prioritization import prioritize
from explainability import explain
from pathlib import Path
import argparse
import gc
import json
import joblib
import sys
import time


def save(path,obj):
    path.write_text(json.dumps(obj,ensure_ascii=False,indent=2,allow_nan=False),encoding="utf8")


def compact(y,s,fam):
    from valider import average_precision
    neg=y=="benign"
    ap, f1={},{}
    for name in FAMILIES:
        pos=y==name
        if not pos.any():continue
        ok=neg|pos
        ap[name]=float(average_precision(pos[ok].astype(int),s[ok]))
        pred=fam==name
        f1[name]=float(2*(pos&pred).sum()/(pos.sum()+pred.sum()))
    return dict(ap=ap,map=float(np.mean(list(ap.values()))) if ap else None,f1=f1,
                faux_positifs=int((neg&(fam!="benign")).sum()),legitimes=int(neg.sum()))


def assess(cache,fold,bundle,tag,omit=None):
    from valider import famille_simple
    scores,ys,labels=[],[],[]
    campaigns,found,budget=set(),set(),[]
    missing_events=detected=0
    omitted_scores=[]
    for i in range(fold,fold+4):
        d=pd.read_parquet(cache/f"d{i}.parquet")
        x=pd.read_parquet(cache/f"x{i}.parquet").to_numpy(dtype="float32")
        y=famille_simple(d.family).to_numpy(dtype=str)
        s,f,anomaly=classify(x,bundle)
        p=prioritize(d,s,f)
        chosen=np.lexsort((d.event_id.to_numpy(str),-p))[:250]
        if omit:
            omitted_scores.extend(s[y==omit].tolist())
            missing_events+=int((y==omit).sum())
            detected+=int(((y==omit)&(f=="unknown")).sum())
        eligible=d.campaign_id.notna().to_numpy() & np.isin(y,[omit] if omit else FAMILIES)
        campaigns.update(d.campaign_id[eligible].tolist())
        found.update(d.campaign_id.iloc[chosen[eligible[chosen]]].tolist())
        budget.extend(y[chosen].tolist())
        scores.append(s)
        labels.append(f)
        ys.append(y)
        if tag=="temporal" and i==17:
            alerts=explain(d,x,s,f,p,bundle,chosen[:10])
            for row,ix in zip(alerts,chosen):
                for factor in row["facteurs"]:
                    col=bundle["names"].index(factor["variable"])
                    assert abs(factor["valeur"]-float(x[ix,col]))<1e-5
            save(cache/"exemples.json",alerts)
        del d,x
    y=np.concatenate(ys)
    f=np.concatenate(labels)
    result=compact(y,np.concatenate(scores),f)
    result.update(campagnes=len(campaigns),vues=len(found),rappel=len(found)/max(len(campaigns),1),
                  budget_benign=budget.count("benign"),total_unknown=int((f=="unknown").sum()),
                  taux_suspects=float(np.mean(f!="benign")))
    if omit:
        result.update(score_median=float(np.median(omitted_scores)),retiree=omit,evenements=missing_events,inconnus=detected,
                      rappel_unknown=detected/max(missing_events,1),budget_retiree=budget.count(omit))
    return result


def perturb(data,cache):
    model=joblib.load(cache/"fold17.joblib")
    measurements={}
    for i,path in enumerate(sorted((data/"train").glob("*.parquet"))[17:21]):
        d,_=clean(path)
        bad=d.target.isin(FAMILIES)
        y=d.target.to_numpy(dtype=str)
        cases={"original":d}
        volume=d.copy()
        volume.loc[bad,"octets"]*=.45
        volume["rows_returned"]=volume.rows_returned.astype(float)
        volume.loc[bad,"rows_returned"]*=.45
        cases["volume_reduit"]=volume
        agent=d.copy()
        agent.loc[bad&agent.type.eq("http"),"user_agent"]="Mozilla/5.0"
        cases["agent_standard"]=agent
        jitter=d.copy()
        shift=np.random.default_rng(SEED+i).integers(-900,901,len(d))
        shifted=d.ts+pd.to_timedelta(shift,unit="s")
        jitter["ts"]=d.ts.where(~bad | shifted.dt.floor("D").ne(d.day),shifted)
        cases["dispersion_temporelle"]=jitter
        partial=d.copy()
        partial["ip"]=d.ip.mask(bad & (np.random.default_rng(SEED+i).random(len(d))<.35))
        cases["ip_manquantes"]=partial
        for name,frame in cases.items():
            score,f,_=classify(features(frame).to_numpy(dtype="float32"),model)
            measurements.setdefault(name,[]).append((y,score,f))
        print(path.name,flush=True)
    return {key:compact(*(np.concatenate(v) for v in zip(*parts))) for key,parts in measurements.items()}


def compare(cache):
    from sklearn.model_selection import train_test_split
    parts,names=joblib.load(cache/"train17.joblib")
    # Fixed-size diagnostic only. Never used for model selection or official scoring.
    rng=np.random.default_rng(SEED)
    mats=parts.copy()
    for i in range(17,21):
        d=pd.read_parquet(cache/f"d{i}.parquet",columns=["target"])
        y=d.target.to_numpy(dtype=str)
        keep=(y!="ignore") & ((y!="benign")|(rng.random(len(y))<.045))
        mats.append((pd.read_parquet(cache/f"x{i}.parquet").to_numpy(dtype="float32")[keep],y[keep]))
    x,y=(np.concatenate(v) for v in zip(*mats))
    idx=np.arange(len(y))
    cutoff=sum(len(p[1]) for p in parts)
    results={}
    for mode,(a,b) in {"temporel":(idx[:cutoff],idx[cutoff:]),"aleatoire":train_test_split(idx,train_size=cutoff,random_state=SEED)}.items():
        model=fit(x[a],y[a],names,np.where(y[a]=="benign",1/.045,1.),quick=False)
        s,f,_=classify(x[b],model)
        results[mode]=compact(y[b],s,f)["map"]
        del model
    return results


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--kit",type=Path,required=True)
    parser.add_argument("--cache",type=Path,required=True)
    parser.add_argument("--data",type=Path,required=True)
    parser.add_argument("--mode",choices=["rolling","compare","robust","omit"],required=True)
    parser.add_argument("--family",choices=FAMILIES,default="web_scan")
    args=parser.parse_args()
    sys.path.insert(0,str(args.kit.resolve()))
    c=args.cache
    if args.mode=="rolling":
        for fold in (9,13,17):
            model=joblib.load(c/f"fold{fold}.joblib")
            result=assess(c,fold,model,"temporal")
            save(c/f"rolling{fold}.json",result)
            print(fold,result,flush=True)
            gc.collect()
    elif args.mode=="compare":
        save(c/"gap.json",compare(c))
    elif args.mode=="robust":
        save(c/"robust.json",perturb(args.data,c))
    else:
        parts,names=joblib.load(c/"train17.joblib")
        x,y=(np.concatenate(v) for v in zip(*parts))
        keep=y!=args.family
        model=fit(x[keep],y[keep],names,np.where(y[keep]=="benign",1/.045,1.),quick=True)
        save(c/f"omit_{args.family}.json",assess(c,17,model,"omit",args.family))
