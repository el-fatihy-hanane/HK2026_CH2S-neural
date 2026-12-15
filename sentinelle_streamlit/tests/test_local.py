"""Tests des onze vues et de l’analyse hors ligne, sans écriture métier."""
import json,sys,time
from pathlib import Path
sys.path.insert(0,str(Path.cwd()))
import agent, data_loader as dl
from streamlit.testing.v1 import AppTest
import psutil

t=time.perf_counter()
q,r,d,rows,c,h,ctx=dl.load(dl.stamp())
svc=dl.services(ctx)
assert len(svc["boards"])==4 and sum(c.values())==q["evenements_uniques"]==sum(h)
a=rows[dl.DEMO]
x=agent.review(a,rows,r,svc)
assert x["recommandation"]=="ESCALADER" and x["preuve"]["log_id"].startswith("d72d17d8")
assert x["decisions"][0]["Décision"]=="escalader" and len(x["original"]["facteurs"])==3
assert any(round(v["rapport"] or 0,2)==5.22 for v in x["references"])
md,raw=agent.exports(x)
assert json.loads(raw)["original"]==a and dl.DEMO in md and "692be3d82ec7" in md
out=[agent.review(i,rows,r,svc) for i in rows.values()]
print("familles",len(set(i["hypothese"] for i in out)),"incertitudes",set(i["incertitude"] for i in out),flush=True)
assert len(set(i["incertitude"] for i in out))>1
bad=agent.review({"facteurs":[{"valeur":"inconnu","habituel":"non renseigné"}]}, {}, {}, {})
assert bad["incertitude"]=="Élevée" and not bad["preuve"] and not bad["decisions"]
from unittest.mock import patch
with patch.object(dl, "FILES", [Path(".local/missing-input")]):
    missing=AppTest.from_file("app.py",default_timeout=45).run()
    assert missing.error and not missing.exception
original=dl.read
def outage(*args):
    raise OSError
dl.read=outage
assert len(dl.services("indisponible")["errors"])==2
dl.read=original
at=AppTest.from_file("app.py",default_timeout=45).run()
for i in range(1,12):
    at.radio(key="nav").set_value(i).run()
    assert not at.exception and not at.error,(i,at.exception,at.error)
    print(i,at.title[0].value,len(at.get("plotly_chart")),flush=True)
at.radio(key="nav").set_value(4).run()
at.selectbox[1].select("unknown").run()
assert set(at.dataframe[0].value["family"])=={"unknown"}
active=at.session_state["active"]
for i in [5,6,10]:
    at.radio(key="nav").set_value(i).run()
    assert at.session_state["active"]==active
print("PASS",time.perf_counter()-t,psutil.Process().memory_info().rss/2**20)
