"""Sentinelle. Read a result set at boot and append human decisions to PostgreSQL."""
import csv
import hashlib
import html
import json
import os
import secrets
from collections import Counter
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlparse, urlencode

import psycopg
from psycopg.rows import dict_row
from psycopg.types.json import Jsonb

ROOT=Path(os.environ["HK_SOUMISSION"])
RESULT=Path(os.environ["HK_RESULTATS"])
TOKEN=secrets.token_hex(20)
OPTIONS={"valider":"Valider","rejeter":"Rejeter","escalader":"Escalader"}
BOARDS={"accepter":"Accepter","refuser":"Refuser"}


def connect():
    return psycopg.connect(host="db",dbname="sentinelle",user="operateur",
        password=Path("/console/password").read_text().strip(),row_factory=dict_row,
        options="-c timezone=UTC")


def read(name):
    return json.loads(name.read_text(encoding="utf-8-sig"))


def esc(x):
    return html.escape(str(x),quote=True)


def fingerprint(files):
    h=hashlib.sha256()
    for f in files:
        with f.open("rb") as src:
            h.update(hashlib.file_digest(src,"sha256").digest())
    return h.hexdigest()


def data():
    quality=read(RESULT/"qualite.json")
    report=read(ROOT/"rapport_validation.json")
    with (RESULT/"alertes.jsonl").open(encoding="utf-8-sig") as f:
        alerts=[json.loads(row) for row in f if row.strip()]
    alerts.sort(key=lambda a:-float(a.get("priority",a["score"])))
    counts=Counter()
    bins=[0]*5
    with (RESULT/"predictions.csv").open(encoding="utf-8-sig",newline="") as f:
        for row in csv.DictReader(f):
            counts[row["family"]]+=1
            bins[min(4,max(0,int(float(row["score"])*5)))]+=1
    return quality,report,alerts,counts,bins


def boards(done):
    q,r,alerts,counts,bins=DATA
    limits=r["seuils_decision"]
    n=max(q["evenements_uniques"],1)
    def rate(k):return f"{q[k]:,} · {q[k]/n:.2%}"
    ap=r["ap_par_famille"]
    weak=[f for f,v in ap.items() if v<limits["ap"]]
    mean=sum(ap.values())/max(len(ap),1)
    suspect=1-counts["benign"]/max(sum(counts.values()),1)
    drift=suspect-r["part_suspects_validation"]
    pending=[a for a in alerts if a["event_id"] not in done]
    unknown=sum(a["family"]=="unknown" for a in pending)
    days=len({a["timestamp"][:10] for a in alerts})
    gate=[("Prédiction",r["temps_predict_s"],limits["prediction_s"]),
          ("Entraînement",r["temps_train_s"],limits["train_s"]),
          ("Mémoire (Mio)",r["memoire_max_mo"],limits["memoire_mio"]),
          ("Écart de mAP",r["reproductibilite_ecart_map"],limits["repro"])]
    fails=[label for label,value,maxval in gate if value is None or value>maxval]
    gap=r["ecart_temporel_aleatoire"]
    risk=abs(gap["temporel"]-gap["aleatoire"])
    reserve=bool(weak or abs(drift)>limits["derive"] or risk>.05 or q["decision"]!="exploiter")
    blocked=bool(fails or q["decision"]=="quarantaine" or mean<.3)
    def card(title,question,metrics,decision,reason,severity):
        return dict(title=title,question=question,metrics=metrics,decision=decision,reason=reason,severity=severity)
    return {
      "D1":card("Qualité des journaux","Peut-on exploiter les journaux reçus ?",[
        ["Lignes",f"{q['lignes_lues']:,}",f"{n:,} événements uniques"],
        ["Doublons",f"{q['doublons_supprimes']:,}","attendu 2 à 3 %"],
        ["Dates perdues",rate("horodatages_irrecuperables"),"réserve à 1 %"],
        ["IP invalides",rate("ip_invalides"),"réserve à 1 %"],
        ["Octets invalides",rate("octets_invalides"),"quarantaine à 5 %"]],
        {"exploiter":"Exploiter","exploiter_avec_reserve":"Exploiter avec réserve","quarantaine":"Quarantaine · faire corriger le collecteur"}[q["decision"]],q["motif"],
        {"exploiter":"ok","exploiter_avec_reserve":"watch","quarantaine":"stop"}[q["decision"]]),
      "D2":card("Santé du modèle","Peut-on se fier aux scores de ce lot ?",[
        ["mAP de validation",f"{mean:.3f}","plancher 0,30"],
        ["Familles faibles",str(len(weak)),f"AP < {limits['ap']}"],
        ["Part suspecte",f"{suspect:.2%}",f"validation {r['part_suspects_validation']:.2%}"],
        ["Écart de fréquence",f"{100*drift:+.2f} pts","alerte ±2 points"]],
        "Ne pas utiliser seul" if mean<.3 else "En service sous surveillance" if reserve else "En service",
        f"{len(weak)} famille(s) sous le seuil ({', '.join(weak) or 'aucune'}). Écart de {100*drift:+.2f} points. Le lot actuel ne permet pas de mesurer l’AP.",
        "stop" if mean<.3 else "watch" if reserve else "ok"),
      "D3":card("File des alertes","Que doit examiner l’analyste en premier ?",[
        ["Alertes",str(len(alerts)),f"250 × {days} jours maximum"],
        ["En attente",str(len(pending)),"objectif 0"],
        ["Inconnues en attente",str(unknown),"revue dès 1"],
        ["Alertes revues",str(len(done)),"une décision ou plus"],["Campagnes vues en validation",f"{r['rappel_campagnes_budget']:.1%}","référence historique uniquement"]],
        "Examiner les inconnues" if unknown else "Traiter par priorité" if pending else "File traitée",
        f"{unknown} cas atypiques et {len(pending)} alertes ouvertes. Aucune action automatique.",
        "watch" if pending else "ok"),
      "D4":card("Mise en production","Peut-on déployer cette version ?",[
        [label,str(value),f"limite {maxval}"+(" s" if i<2 else "")] for i,(label,value,maxval) in enumerate(gate)]
        +[["Écart temporel / aléatoire",f"{risk:.4f}","revue > 0,05"]],
        "Ne pas déployer" if blocked else "Déployer avec réserves" if reserve else "Déployer",
        f"{len(fails)} limite(s) technique(s) dépassée(s). {len(weak)} famille(s) à surveiller. Validation humaine requise.",
        "stop" if blocked else "watch" if reserve else "ok")}


def journal():
    with connect() as db:
        return db.execute("SELECT * FROM decisions WHERE contexte=%s ORDER BY id DESC",(CONTEXT,)).fetchall()


def record(form):
    target=form.get("event_id","")
    choice=form.get("decision","")
    author=form.get("auteur","").strip()
    reason=form.get("motif","").strip()
    if not (1<=len(author)<=80 and 4<=len(reason)<=500 and form.get("token")==TOKEN):
        raise ValueError("Auteur, motif (4 à 500 caractères) et contexte valide requis.")
    board=target in ("D1","D2","D3","D4")
    if choice not in (BOARDS if board else OPTIONS) or (not board and target not in INDEX):
        raise ValueError("Objet ou décision invalide.")
    with connect() as db:
        db.execute("SELECT pg_advisory_xact_lock(202627)")
        previous=db.execute("SELECT DISTINCT event_id FROM decisions WHERE contexte=%s AND event_id IS NOT NULL",(CONTEXT,)).fetchall()
        done={row["event_id"] for row in previous}
        proposal=boards(done)[target]["decision"] if board else INDEX[target]["action_proposee"]
        if form.get("proposition")!=proposal:
            raise ValueError("La proposition a changé. Actualisez la page.")
        db.execute("""INSERT INTO decisions(contexte,tableau,event_id,proposition,decision,accord,auteur,motif,version)
                    VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
                    (CONTEXT,target if board else "D3",None if board else target,proposal,choice,
                     choice in ("accepter","valider"),author,reason,VERSION))
        if not board:done.add(target)
        db.execute("UPDATE analyses SET overview=%s WHERE id=%s",(Jsonb(boards(done)),CONTEXT))


def decision_form(target,proposal,choices):
    return f"""<form method="post" action="/decision" class="decision">
    <input type="hidden" name="token" value="{TOKEN}"><input type="hidden" name="event_id" value="{esc(target)}">
    <input type="hidden" name="proposition" value="{esc(proposal)}">
    <select name="decision" aria-label="Décision" required><option value="">Décision…</option>
    {"".join(f'<option value="{k}">{v}</option>' for k,v in choices.items())}</select>
    <input required name="auteur" placeholder="Auteur" maxlength="80" aria-label="Auteur">
    <input required name="motif" placeholder="Motif de la décision" minlength="4" maxlength="500" aria-label="Motif">
    <button>Enregistrer</button></form>"""


def page(title,content):
    nav="".join(f'<a href="{path}">{label}</a>' for path,label in [
        ("/","Vue d’ensemble"),("/alertes","Alertes"),("/journal","Décisions"),("/preuve","Preuve"),("http://127.0.0.1:3000","Grafana ↗")])
    return f"""<!DOCTYPE html><html lang="fr"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
    <title>{esc(title)} · Sentinelle</title><style>{CSS}</style><body>
    <header><nav><strong>◈ &nbsp; SENTINELLE</strong>{nav}</nav></header>
    <main><small>NEURAL_HACK &nbsp; / &nbsp; SOC &nbsp; / &nbsp; {CONTEXT[:10]}</small><h1>{esc(title)}</h1>
    {content}</main><footer>Modèle {VERSION[:12]} · Horaires UTC · Aucune mesure de blocage automatique</footer></body></html>"""


def table(head,rows):
    return '<div class="scroll"><table><thead><tr>'+''.join(f"<th>{esc(h)}</th>" for h in head)+'</tr></thead><tbody>'+''.join(
        '<tr>'+''.join(f"<td>{esc(v)}</td>" for v in row)+'</tr>' for row in rows)+'</tbody></table></div>'


def home(done):
    q,r,alerts,counts,bins=DATA
    cards=[]
    for k,b in boards(done).items():
        extra=""
        if k=="D1":
            extra=table(["Collecteur","Uniques","Dates","IP","Octets"],[(name,v["lignes"],v["horodatages_irrecuperables"],v["ip_invalides"],v["octets_invalides"]) for name,v in q["par_collecteur"].items()])
        if k=="D2":
            extra=table(["Famille","AP validation","Classés"],[(f,round(v,4),counts[f]) for f,v in r["ap_par_famille"].items()])
            extra+=table(["Score · tranches de 0,2","Effectif"],[(f"{i/5:.1f} – {(i+1)/5:.1f}",v) for i,v in enumerate(bins)])
        if k=="D3":
            extra=table(["Jour UTC","Événements","Suspects","Inconnus"],[(day,v["total"],v["suspects"],v["inconnus"]) for day,v in q["jours"].items()])
            extra+=table(["Action proposée","Alertes"],Counter(a["action_proposee"] for a in alerts).most_common())
        if k=="D4":
            extra=table(["Protocole","mAP échantillonnée"],r["ecart_temporel_aleatoire"].items())
            extra+=table(["Validation temporelle","mAP"],[(name,round(obj["map_familles_connues"],4)) for name,obj in [("Baseline",r["baseline"]),("Sentinelle",r)]])
        links='<a href="/alertes">Ouvrir la file →</a>' if k=="D3" else ""
        cards.append(f"""<article><small>{k}</small><h2>{b['title']}</h2><p>{b['question']}</p>
        {table(["Indicateur","Mesure","Référence"],b["metrics"])}
        <h3 class="{b['severity']}">{esc(b['decision'])}</h3><p>{esc(b['reason'])}</p>
        {decision_form(k,b['decision'],BOARDS)}<details><summary>Détail des mesures</summary>{extra}</details>{links}</article>""")
    return page("Décisions opérationnelles",'<div class="cards">'+"".join(cards)+"</div>")


def queue(params,done):
    alerts=DATA[2]
    controls=""
    for label,key in [("Jour","jour"),("Famille","family"),("Action","action_proposee"),("Statut","statut")]:
        opts=sorted({str(a[key]) if key in a else a["timestamp"][:10] for a in alerts}) if key!="statut" else ["En attente","Traitée"]
        chosen=params.get(key,"")
        choices="".join(f'<option {"selected" if v==chosen else ""}>{esc(v)}</option>' for v in opts)
        controls+=f'<label>{label}<select name="{key}"><option value="">Tous</option>{choices}</select></label>'
    for k in ("score","priority"):
        controls+=f'<label>{k} min.<input type="number" step="any" name="{k}" value="{esc(params.get(k,""))}"></label>'
    rows=[]
    for a in alerts:
        status="Traitée" if a["event_id"] in done else "En attente"
        fields=dict(a,jour=a["timestamp"][:10],statut=status)
        if any(params.get(k) and params[k]!=fields[k] for k in ("jour","family","action_proposee","statut")):continue
        if any(params.get(k) and a[k]<float(params[k]) for k in ("score","priority")):continue
        href="/alerte?"+urlencode({"id":a["event_id"]})
        rows.append(f"""<a class="line" href="{esc(href)}"><b>{esc(a['family'])}</b>
        <span>{esc(a['timestamp'][:19])}</span><span>Score {a['score']:.4f}</span>
        <span>Priorité {a['priority']:.3f}</span><span>{esc(a['action_proposee'])}</span><b>{status} →</b></a>""")
    offset=max(0,int(params.get("page",0)))*40
    links=" ".join(f'<a href="?{esc(urlencode(dict(params,page=i)))}">{i+1}</a>' for i in range((len(rows)+39)//40))
    return page("Alertes à traiter",f'<form class="filters">{controls}<button>Filtrer</button></form><p>{len(rows)} alertes · <a href="/alertes?family=unknown">Inconnues</a></p>'+"".join(rows[offset:offset+40])+f"<p>Pages {links}</p>")


def receipt(r):
    target=r["event_id"]
    ref=esc(r["tableau"])
    if target:
        ref+=f' · <a href="/alerte?{esc(urlencode({"id":target}))}">{esc(target)}</a>'
    return f"""<article class="receipt"><small>{ref} · N° {r['id']}</small>
       <h2>{esc(r['decision'].upper())}</h2>
       <p><b>{esc(r['auteur'])}</b> · {r['quand'].strftime('%d/%m/%Y à %H:%M:%S UTC')} · Proposition initiale <b>{esc(r['proposition'])}</b></p>
       <p style="max-width:90ch;white-space:pre-line">{esc(r['motif'])}</p>
       <small>SHA-256 · {esc(r['empreinte'][:16])}… &nbsp; / &nbsp; Version · {esc(r['version'][:12])}</small>
       </article>"""


def detail(a,log):
    history="".join(receipt(r) for r in log if r["event_id"]==a["event_id"])
    form=decision_form(a["event_id"],a["action_proposee"],OPTIONS)
    if history:
        form='<details><summary>Ajouter une nouvelle décision</summary>'+form+'</details>'
    facts="".join(f"<li>{esc(f['phrase'])}</li>" for f in a["facteurs"])
    return page(a["family"],f"""<article><small>{esc(a['event_id'])} · {esc(a['timestamp'])}</small>
        <h2>Score {a['score']:.5f} &nbsp; / &nbsp; Priorité {a['priority']:.4f}</h2>
        <ol>{facts}</ol><h3 class="watch">{esc(a['action_proposee'])}</h3><p>{esc(a['pourquoi'])}</p>
        {form}</article>{history}""")


class Handler(BaseHTTPRequestHandler):
    def send_html(self,body,status=200,mime="text/html"):
        data=body.encode()
        self.send_response(status)
        self.send_header("Content-Type",mime+"; charset=utf-8")
        self.send_header("Content-Length",str(len(data)))
        self.send_header("Cache-Control","no-store")
        self.send_header("X-Frame-Options","DENY")
        self.end_headers()
        self.wfile.write(data)

    def do_GET(self):
        url=urlparse(self.path)
        p={k:v[0] for k,v in parse_qs(url.query).items()}
        if url.path=="/sante":
            self.send_html(json.dumps(dict(ok=True,contexte=CONTEXT,evenements=sum(DATA[3].values()),alertes=len(INDEX))),mime="application/json")
            return
        log=journal()
        done={r["event_id"] for r in log if r["event_id"]}
        try:
            if url.path=="/": body=home(done)
            elif url.path=="/alertes": body=queue(p,done)
            elif url.path=="/alerte": body=detail(INDEX[p["id"]],log)
            elif url.path=="/journal":
                rows=[(r["id"],r["quand"].isoformat(),r["event_id"] or r["tableau"],r["proposition"],r["decision"],r["motif"],r["auteur"],r["empreinte"][:12],r["tableau"],"Oui" if r["accord"] else "Non",r["version"][:12],r["contexte"][:12]) for r in log]
                summary="".join(receipt(r) for r in log[:10]) or "<article>Aucune décision pour ce lot.</article>"
                body=page("Journal des décisions",summary+'<details><summary>Toutes les décisions et références techniques</summary>'+table(["Nº","UTC","Objet","Proposition","Décision","Motif","Auteur","SHA-256","Tableau","Accord","Modèle","Contexte"],rows)+"</details>")
            elif url.path=="/preuve":
                f=RESULT/"preuve_phase1.json"
                proof=read(f) if f.exists() else {}
                body=page("De l’alerte à la preuve",'<article>Ingestion de démonstration séparée des journaux historiques.'+
                    ('<p><a href="/alerte?'+esc(urlencode({"id":proof.get("event_id")}))+'">Revoir l’alerte et la décision D3 →</a></p>'+table(["Contrôle","Valeur"],proof.items()) if proof.get("event_id") in INDEX else "<p>Exécutez l’adaptateur sur une alerte de ce fichier.</p>")+"</article>")
            else:return self.send_error(404)
        except (KeyError,ValueError):
            return self.send_error(400)
        self.send_html(body)

    def do_POST(self):
        if self.path!="/decision":return self.send_error(404)
        try:
            length=int(self.headers.get("Content-Length",0))
            if not 0<length<12000:raise ValueError("Taille de formulaire invalide.")
            record({k:v[0] for k,v in parse_qs(self.rfile.read(length).decode()).items()})
        except ValueError as error:
            return self.send_html(page("Décision refusée",esc(error)),400)
        self.send_response(303)
        self.send_header("Location","/journal")
        self.end_headers()


if __name__=="__main__":
    CSS=Path(__file__).with_name("style.css").read_text()
    DATA=data()
    INDEX={a["event_id"]:a for a in DATA[2]}
    VERSION=DATA[1]["modele_sha256"]
    CONTEXT=fingerprint([RESULT/name for name in ("predictions.csv","qualite.json","alertes.jsonl")]+[ROOT/"rapport_validation.json"])
    done={r["event_id"] for r in journal() if r["event_id"]}
    with connect() as db:
        db.execute("""INSERT INTO analyses(id,version,overview,days) VALUES(%s,%s,%s,%s)
          ON CONFLICT(id) DO UPDATE SET created_at=now(),overview=excluded.overview""",
          (CONTEXT,VERSION,Jsonb(boards(done)),Jsonb(DATA[0]["jours"])))
    ThreadingHTTPServer(("0.0.0.0",8080),Handler).serve_forever()
