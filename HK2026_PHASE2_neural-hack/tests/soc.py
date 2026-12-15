"""Test HTTP local. Lecture seule."""
import json, sys
from urllib.request import urlopen
from urllib.request import Request
from pathlib import Path

def call(path, body=None, port=8080):
    with urlopen(f"http://127.0.0.1:{port}"+path,data=body,timeout=20) as response:
        return response.read().decode()

root=Path(sys.argv[1])
a=json.loads(next((root/"alertes.jsonl").open(encoding="utf8")))
health=json.loads(call("/sante"))
print(health)
assert health["evenements"]==json.loads((root/"qualite.json").read_text(encoding="utf8"))["evenements_uniques"]
for url in ("/","/alertes","/alertes?family=unknown","/journal","/preuve","/alerte?id="+a["event_id"]):
    page=call(url)
    assert len(page)>200
dashboard=json.loads(call("/api/dashboards/uid/neural-sentinelle",port=3000))["dashboard"]
panels=[p for p in dashboard["panels"] if p["type"]!="row"]
assert len(panels)==16
for p in panels:
    queries=[dict(t,datasource=p["datasource"],intervalMs=60000,maxDataPoints=1000) for t in p["targets"]]

    req=Request("http://127.0.0.1:3000/api/ds/query",json.dumps({"queries":queries,"from":"1772323200000","to":"1775001599000"}).encode(),{"Content-Type":"application/json"})
    try:
        results=json.load(urlopen(req,timeout=10))["results"]
    except Exception as e:
        if hasattr(e,"read"): print(e.read()[:400])
        raise
    for r in results.values():
        assert "error" not in r and r["frames"],p["title"]
        print(p["id"],len((r["frames"][0]["data"]["values"] or [[]])[0]))
