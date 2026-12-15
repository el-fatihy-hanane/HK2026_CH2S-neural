"""Les données détaillées restent locales. Aucun modèle n'est désérialisé."""
import hashlib
import json
import os
from pathlib import Path
from urllib.request import build_opener, ProxyHandler, HTTPRedirectHandler
import numpy as np
import pandas as pd
import streamlit as st
from bs4 import BeautifulSoup

BASE = Path(__file__).resolve().parent
SUB = BASE.parent / "HK2026_PHASE2_neural-hack"
RESULT = Path(os.getenv("HK_RESULTATS", BASE.parents[1]/"sentinelle-local/results"))
FILES = [RESULT/f for f in ["predictions.csv","qualite.json","alertes.jsonl"]] + [SUB/"rapport_validation.json"]
ZIP = BASE.parents[1]/"remise-phase2/HK2026_PHASE2_neural-hack.zip"
SOC = "http://127.0.0.1:8080"
GRAF = "http://127.0.0.1:3000"
DEMO = "e38e70e1be8f8f99b"


def stamp():
    return tuple((str(p),p.stat().st_size,p.stat().st_mtime_ns) for p in FILES)


@st.cache_data(max_entries=2,show_spinner=False)
def load(version):
    csv,quality,alerts,report = FILES
    q,r = (json.loads(p.read_text(encoding="utf-8-sig")) for p in (quality,report))
    if not {"jours","par_collecteur","evenements_uniques"} <= q.keys() or not {"seuils_decision","analyse_budget","ap_par_famille","baseline"} <= r.keys():
        raise ValueError("Rapport ou qualité incomplets")
    h=hashlib.sha256()
    for path in FILES:
        with path.open("rb") as src:
            h.update(hashlib.file_digest(src,"sha256").digest())
    rows=[json.loads(line) for line in alerts.read_text(encoding="utf-8-sig").splitlines() if line.strip()]
    by_id={a["event_id"]:a for a in rows}
    df=pd.DataFrame(rows,columns=["event_id","timestamp","family","score","priority","action_proposee"])
    df["jour"]=df.timestamp.str[:10] if len(df) else pd.Series(dtype=str)
    df=df.sort_values(["jour","priority","event_id"],ascending=[True,False,True]).reset_index(drop=True)
    df["rang"]=df.groupby("jour").cumcount()+1
    counts={}
    hist=np.zeros(20,dtype=int)
    for part in pd.read_csv(csv,usecols=["family","score"],dtype={"family":"category","score":"float32"},chunksize=100000):
        for k,v in part.family.value_counts().items():
            counts[k]=counts.get(k,0)+int(v)
        hist+=np.histogram(part.score,bins=20,range=(0,1))[0]
    if sum(counts.values())!=q["evenements_uniques"] or len(by_id)!=len(df):
        raise ValueError("Sorties incohérentes")
    return q,r,df,by_id,counts,hist,h.hexdigest()


class LocalOnly(HTTPRedirectHandler):
    def redirect_request(self,*args):
        return None


def read(port,path):
    opener=build_opener(ProxyHandler({}),LocalOnly())
    with opener.open(f"http://127.0.0.1:{port}{path}",timeout=1.5) as f:
        return f.read()


def table(node):
    return [[td.get_text(strip=True) for td in tr.select("td")] for tr in node.select("tr") if tr.select("td")]


@st.cache_data(ttl=12,show_spinner=False)
def services(context):
    output=dict(boards=[],journal=[],proof={},errors=[],grafana=False)
    try:
        output["grafana"]=json.loads(read(3000,"/api/health"))["database"]=="ok"
    except Exception:
        output["errors"].append("Grafana indisponible")
    try:
        if json.loads(read(8080,"/sante"))["contexte"]!=context:
            raise ValueError
    except Exception:
        output["errors"].append("Console indisponible ou lot différent • aucune décision rattachée")
        return output
    for url in ("/","/journal","/preuve"):
        try:
            page=BeautifulSoup(read(8080,url),"html.parser")
            if page.main.small.get_text(strip=True).endswith(context[:10]) is False:
                raise ValueError
            if url=="/":
                for card in page.select("article"):
                    output["boards"].append(dict(code=card.small.text,title=card.h2.text,
                        question=card.p.text,metrics=table(card.table),choice=card.h3.text,
                        reason=card.h3.find_next("p").text))
            elif url=="/journal":
                keys=["N°","UTC","Objet","Proposition","Décision","Motif","Auteur","SHA-256 abrégé","Tableau","Accord","Modèle","Contexte"]
                output["journal"]=[dict(zip(keys,row)) for row in table(page) if len(row)==len(keys)]
            else:
                output["proof"]=dict(table(page))
        except Exception:
            output["errors"].append("Lecture indisponible sur "+url)
    return output
