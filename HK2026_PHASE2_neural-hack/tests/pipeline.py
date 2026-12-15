"""Tests sans fixture embarquée. Exécuter depuis la racine de la soumission."""
from pathlib import Path
import sys, json, tempfile, unittest, collections
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from cleaning import clean, addresses, byte_count, utc, pd, np
from features import features
from predict import daily
import joblib

class Pipeline(unittest.TestCase):
    def test_dates(self):
        d=utc(pd.Series(["28/03/2026 12:00:00","29/03/2026 12:00:00","29/03/2026 02:13:00",
            "25/10/2026 02:00:00","2026-03-28T12:00:00+01:00","1774695600000","?"]))
        self.assertEqual(d.dt.hour.fillna(-1).tolist(),[11,10,-1,-1,11,11,-1])
    def test_values(self):
        self.assertEqual(addresses(pd.Series(["::ffff:010.1.2.3","1.2.3.4:123","999.2.3.4"])).fillna("?").tolist(),
            ["10.1.2.3","1.2.3.4","?"])
        self.assertEqual(byte_count(pd.Series(["2 kB","1,200 B","-1","4294967295"])).fillna(-1).tolist(),[2000,1200,-1,-1])
    def test_legacy(self):
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"test.parquet"
            d=pd.DataFrame(dict(event_id=["a","a","b"],client_ip=["-","10.1.2.3","-"],host="h",ua="x",endpoint="/",
                timestamp=["?","2026-03-10T00:00:00Z","?"],source_type="PG",duration_ms=.5,
                bytes_out="0",rows_returned=1,family="SQL Injection",label=[1,1,0],campaign_id="x"))
            d.to_parquet(f)
            df,q=clean(f)
            self.assertEqual(df.target.tolist(),["sqli","ignore"])
            self.assertEqual(df.ms.tolist(),[500,500])
            self.assertEqual(q["doublons_supprimes"],1)
            self.assertEqual(q["horodatages_irrecuperables"],1)
            self.assertEqual(q["ip_invalides"],1)
    def test_features(self):
        import pyarrow.parquet as pq
        from pyarrow import Table
        with tempfile.TemporaryDirectory() as tmp:
            f=Path(tmp)/"sample.parquet"
            first=sorted((data/"train").glob("*.parquet"))[0]
            batch=next(pq.ParquetFile(first).iter_batches(batch_size=3000))
            pq.write_table(Table.from_batches([batch]),f)
            d,_=clean(f)
            x=features(d)
            shuffled=d.sample(frac=1,random_state=8)
            for k in ("event_id","session_id","campaign_id","label","family","target"):
                shuffled[k]="X"
            np.testing.assert_allclose(x.to_numpy()[shuffled.index],features(shuffled).to_numpy())
            model=joblib.load("model.joblib")
            self.assertEqual(model["names"],list(x))
            p,_=daily(d,model,False)
            t,_=daily(d,model,False)
            np.testing.assert_allclose(p.score,t.score,atol=1e-10)
            self.assertTrue((p.family==t.family).all())

def check(path,days):
    q=json.loads((path/"qualite.json").read_text(encoding="utf8"))
    p=pd.read_csv(path/"predictions.csv")
    assert p.event_id.is_unique and len(p)==q["evenements_uniques"]==q["lignes_lues"]-q["doublons_supprimes"]
    assert p.score.between(0,1).all() and np.isfinite(p.priority).all()
    alerts=[json.loads(s) for s in (path/"alertes.jsonl").read_text(encoding="utf8").splitlines()]
    counts=collections.Counter(a["timestamp"][:10] for a in alerts)
    assert len(counts)==days and max(counts.values())<=250
    assert len(alerts)==len({a["event_id"] for a in alerts})
    idx=p.set_index("event_id")
    for a in alerts:
        assert len({f["variable"] for f in a["facteurs"]})==3 and a["pourquoi"]
        row=idx.loc[a["event_id"]]
        assert abs(row.priority-a["priority"])<1e-10 and row.family==a["family"]
    print(path.name, counts)

if __name__=="__main__":
    data=Path(sys.argv[1])
    for arg in sys.argv[2:]:
        check(Path(arg),1 if Path(arg).name=="jour" else 4)
    unittest.main(argv=sys.argv[:1],verbosity=2)
