"""Vérifier deux prédictions de bout en bout sur le même extrait désordonné."""
import sys
import tempfile
import json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from predict import run
from cleaning import np,pd
import pyarrow.parquet as pq

def test(source):
    frame=next(pq.ParquetFile(source).iter_batches(batch_size=12000)).to_pandas()
    frame=frame.drop_duplicates("event_id").reset_index(drop=True)
    frame.loc[0,"timestamp"]=None
    frame.loc[1,"src_ip"]="adresse inconnue"
    frame.loc[2,"auth_result"]="INDETERMINE"
    frame.loc[3,"user_agent"]=None
    frame.loc[4,"bytes_out"]="?"
    frame=pd.concat([frame,frame.iloc[:40]],ignore_index=True)
    results=[]
    with tempfile.TemporaryDirectory() as tmp:
        path=Path(tmp)
        for data in (frame,frame.sample(frac=1,random_state=260315)):
            data.to_parquet(path/"entree.parquet",index=False)
            run(path/"entree.parquet",path/"p.csv",path/"a.jsonl",path/"q.json")
            p=pd.read_csv(path/"p.csv").set_index("event_id").sort_index()
            a=[json.loads(line) for line in (path/"a.jsonl").read_text(encoding="utf8").splitlines()]
            q=json.loads((path/"q.json").read_text(encoding="utf8"))
            assert q["doublons_supprimes"]==40
            assert len(p)==frame.event_id.nunique()
            results.append((p,[item["event_id"] for item in a]))
    (p,a),(other,b)=results
    assert p.family.equals(other.family)
    np.testing.assert_allclose(p.score,other.score,atol=1e-10,rtol=1e-8)
    np.testing.assert_allclose(p.priority,other.priority,atol=1e-10,rtol=1e-8)
    assert a==b,"Ordre de tri variable"
    print("Permutation PASS",len(p),len(a))

if __name__=="__main__":
    test(sys.argv[1])
