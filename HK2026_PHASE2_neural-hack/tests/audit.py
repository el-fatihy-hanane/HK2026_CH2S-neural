"""Audit indépendant des compteurs et revue de dix alertes par recalcul."""
from pathlib import Path
import sys, json, re, datetime, ipaddress, collections
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cleaning import pd, np, clean
from features import features
from detection import classify
import joblib

def check_quality(path,q):
    # Une seconde implémentation sur les valeurs brutes distinctes, sans appeler clean.
    raw=pd.read_parquet(path,columns=["event_id","source_type","src_ip","bytes_out","timestamp"])
    def ip_valid(s):
        try:
            s=re.sub(r":\d+$","",s.strip().lower().removeprefix("::ffff:"))
            ipaddress.IPv4Address(".".join(str(int(p)) for p in s.split(".")))
            return True
        except ValueError:
            return False
    def volume(s):
        try:
            v=s.strip().lower().replace(",","").replace(" ","")
            n=float(v.removesuffix("b").removesuffix("k"))
            return 0<=n*(1000 if v.endswith("kb") else 1)<2**32-1
        except ValueError:
            return False
    def date(s):
        try:
            if s.isdigit() and len(s)==13:
                dt=datetime.datetime.fromtimestamp(int(s)/1000,tz=datetime.timezone.utc)
            elif "/" in s:
                dt=datetime.datetime.strptime(s,"%d/%m/%Y %H:%M:%S")
            else:
                dt=datetime.datetime.fromisoformat(s)
            return dt.year>=2026
        except (ValueError,OverflowError,OSError):
            return False
    result={"lignes_lues":len(raw),"doublons_supprimes":int(raw.event_id.duplicated().sum()),"evenements_uniques":raw.event_id.nunique()}
    for key,column,fn in [("ip_invalides","src_ip",ip_valid),("octets_invalides","bytes_out",volume),("horodatages_irrecuperables","timestamp",date)]:
        df=raw[raw.source_type.str.lower().str.strip()=="http"] if column=="bytes_out" else raw
        s=df[column].astype("string[pyarrow]").fillna("")
        ok=s.map({v:fn(v) for v in s.unique()})
        result[key]=int((~ok.groupby(df.event_id,sort=False).any()).sum())
    print("Contrôle indépendant",result,flush=True)
    for key,value in result.items():
        assert q[key]==value,(key,value,q[key])
    return result

def review(path,results):
    q=json.loads((results/"qualite.json").read_text(encoding="utf8"))
    counts=check_quality(path,q)
    alerts=[json.loads(line) for line in (results/"alertes.jsonl").read_text(encoding="utf8").splitlines()]
    pred=pd.read_csv(results/"predictions.csv").set_index("event_id")
    model=joblib.load("model.joblib")
    d,_=clean(path)
    examined=[]
    for day,g in d.dropna(subset=["day"]).groupby("day"):
        daily=[a for a in alerts if a["timestamp"][:10]==str(day.date())]
        ranked=pred.loc[g.event_id].reset_index().sort_values(["priority","event_id"],ascending=[False,True])
        assert set(ranked.event_id[:250])=={a["event_id"] for a in daily}
        if examined: continue
        x=features(g)
        x.index=g.event_id
        for alert in daily[::25][:10]:
            e=alert["event_id"]
            chosen=x.loc[e].to_numpy()
            src=int(chosen[0]+2*chosen[1])
            audit=[]
            for f in alert["facteurs"]:
                j=model["names"].index(f["variable"])
                sample=chosen.copy()
                ref={"médiane":1,"borne basse":0,"borne haute":2}[f["reference"]]
                sample[j]=model["ref"][src,ref,j]
                gain=alert["score"]-float(classify(sample[None,:],model)[0][0])
                assert np.isclose(chosen[j],f["valeur"],atol=1e-6)
                assert abs(gain-f["impact"])<1e-7
                audit.append([f["variable"],f["valeur"],round(gain,8)])
            examined.append([alert["family"],audit])
            print(examined[-1],flush=True)
    assert len(examined)==10
    return {"qualite":counts,"controle_facteurs":examined,"effets_non_positifs":sum(f["impact"]<=0 for a in alerts for f in a["facteurs"]),
        "alertes_par_famille":dict(collections.Counter(a["family"] for a in alerts))}

if __name__=="__main__":
    result=review(Path(sys.argv[1]),Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(json.dumps(result,ensure_ascii=False,indent=2),encoding="utf8")
