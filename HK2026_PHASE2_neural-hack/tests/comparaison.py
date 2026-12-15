"""Ablations sur la validation officielle, hors entraînement et hors prédiction jury."""
import sys
from pathlib import Path
sys.path[:0]=[str(Path(__file__).resolve().parents[1]),sys.argv[1]]
from cleaning import clean, pd, np
from features import features
from detection import SEED, classify
from anomaly import tail
from sklearn.ensemble import IsolationForest
from valider import mesurer, famille_simple
import joblib,json
from collections import defaultdict

def run(val,cache,res,out):
    out.mkdir(exist_ok=True,parents=True)
    model=joblib.load(res/"model.joblib")
    parts,names=joblib.load(cache/"train17.joblib")
    normal=np.concatenate([x[y=="benign"] for x,y in parts])
    iso=IsolationForest(random_state=SEED,n_estimators=40,max_samples=512,n_jobs=4).fit(normal)
    del normal,parts
    labels=pd.read_parquet(val/"etiquettes.parquet").drop_duplicates("event_id").set_index("event_id")
    real=famille_simple(labels.family)
    pred=pd.read_csv(res/"predictions.csv").set_index("event_id")
    d,q=clean(val/"entree.parquet")
    traps=defaultdict(lambda:[0,0])
    for i,(_,day) in enumerate(d.groupby("day",dropna=False,sort=True)):
        day=day.reset_index(drop=True)
        frame=features(day)
        x=frame.to_numpy("float32")
        ids=day.event_id
        rows=pred.loc[ids].reset_index()
        negatives=real.loc[ids].eq("benign").to_numpy()
        flagged=rows.family.ne("benign").to_numpy()
        for group,mask in {
            "exploration_web":frame.web_routes>=20,
            "affluence":frame.trafic_route_5min>=500,
            "erreur_500":frame.code_http==500,
            "gros_transfert":(frame.octets>=1e6)|(frame.lignes_lues>=1000),
            "echecs_ssh_repetes":(frame.ssh==1)&(frame.echecs_compte>=10),
            "automatisation":frame.automatisation==1,
            "compte_service":day.user.fillna("").str.lower().str.contains("svc|service|backup|cron"),
            "sonde":day.user_agent.fillna("").str.lower().str.contains("monitor|probe|health")
        }.items():
            selected=negatives&mask.to_numpy(dtype=bool)
            traps[group][0]+=int(selected.sum())
            traps[group][1]+=int((selected&flagged).sum())
        candidates={"hgb":model["binary"].predict_proba(x)[:,1],"isolation":-iso.score_samples(x),
            "quantiles":tail(x,model),"sans_diversification":rows.score.values}
        for key,scores in candidates.items():
            rows.assign(score=scores,priority=scores).to_csv(out/(key+".csv"),index=False,header=i==0,mode="a" if i else "w")
        print(i,flush=True)
    report={"negatifs_difficiles":traps}
    for key in candidates:
        m=mesurer(val,out/(key+".csv"))
        report[key]={k:m[k] for k in ("ap_par_famille","map_familles_connues","rappel_campagnes_budget")}
    (out/"comparaison.json").write_text(json.dumps(report,indent=2),encoding="utf8")

if __name__=="__main__":
    run(*map(Path,sys.argv[2:]))
