"""Analyse déterministe et sans effet de bord, après la priorisation officielle."""
from datetime import datetime, timezone
import json
import math
import re

PLAYBOOK={
    "brute_force":("Échecs SSH répétés","Clé expirée ou maintenance","Vérifier la chronologie des refus puis des succès par compte.","journal d’authentification et calendrier de maintenance"),
    "credential_stuffing":("Tentatives réparties entre comptes","Passerelle partagée ou reprise de session","Comparer les refus aux connexions habituelles des comptes concernés.","confirmation du titulaire et historique des accès"),
    "web_scan":("Exploration de routes","Audit autorisé ou indexation","Comparer la diversité des routes et les codes HTTP au périmètre autorisé.","mandat et calendrier d’audit"),
    "sqli":("Injection SQL suspectée","Recherche complexe parfaitement légitime","Examiner les paramètres autorisés et le résultat. Vérifier le rapprochement HTTP et DB.","requête expurgée et identifiant de corrélation HTTP et DB"),
    "ddos":("Pression sur la disponibilité","Campagne commerciale ou incident de production","Comparer la charge, les sources et les destinations aux pics habituels.","mesures de saturation et calendrier commercial"),
    "exfiltration":("Transfert inhabituel","Sauvegarde ou export planifié","Rapprocher les volumes de la fenêtre prévue et vérifier le mandat du compte.","autorisation de transfert et destination"),
    "lateral_movement":("Déplacement interne possible","Administration de parc","Rapprocher les succès et les hôtes concernés des tâches de maintenance.","périmètre des machines et ordre de mission"),
    "unknown":("Anomalie non attribuée","Nouvelle application ou changement de collecte","Demander une seconde lecture de la série sans attribuer de famille.","contexte de changement et observation indépendante"),
    "benign":("Activité classée nominale","Usage ordinaire","Surveiller une éventuelle répétition avant de clore le signal.","contexte métier et absence de signal contraire")
}


def numeric(x):
    try:
        value=float(str(x).replace(",","."))
        return value if math.isfinite(value) else None
    except (ValueError,TypeError):
        return None


def reference(factor):
    text=str(factor.get("habituel","")).strip()
    match=re.search(r"(?:p95\s+| à )([0-9.,]+(?:e[+-]?\d+)?)$",text,re.I)
    value=numeric(factor.get("valeur"))
    high=numeric(match[1]) if match else None
    binary=factor.get("variable","").removeprefix("amont_") in {"ssh","base","interne","anonyme","echec_ssh","refus_http","automatisation","navigateur","recherche","connexion","lecture","methode_post","mot_de_passe","nuit","utilisateur_invalide","erreur_db","lecture_sensible","route_sensible"}
    ratio=value/high if not binary and high and high>0 and value is not None and value>=0 else None
    return dict(variable=factor.get("variable","inconnue"),observation=value,p95=high,rapport=ratio)


def related(a,rows):
    # Même jour et prédiction uniquement. Aucune identité partagée ne peut en être déduite.
    return sum(1 for b in rows.values() if a.get("timestamp") and b.get("family")==a.get("family")
               and b.get("timestamp","")[:10]==a["timestamp"][:10] and b.get("event_id")!=a.get("event_id"))


def review(a,rows,r,svc):
    family=a.get("family") or "unknown"
    title,alternative,check,missing=PLAYBOOK.get(family,PLAYBOOK["unknown"])
    factors=a.get("facteurs") or []
    refs=[reference(f) for f in factors]
    facts=[f"{x['variable']} · {f.get('valeur','indisponible')} · référence {f.get('habituel','absente')}" for x,f in zip(refs,factors)]
    positives=[f"{x['variable']} · {x['rapport']:.2f} fois le p95".replace(".",",") for x in refs if x["rapport"] is not None and x["rapport"]>1]
    weak=[x["variable"] for x in refs if x["rapport"] is not None and x["rapport"]<=1]
    ap=r.get("ap_par_famille",{}).get(family)
    issues=["Le score est un indice de classement. Les alertes ne contiennent pas de confirmation indépendante."]
    if family=="sqli" or any(x["variable"].startswith("amont_") for x in refs):
        issues.append("Le rapprochement temporel HTTP et DB reste incertain. Il ne prouve pas l’identité ni la causalité.")
    if len(factors)!=3 or any(x["observation"] is None or x["p95"] is None for x in refs):
        issues.append("Certaines références ou observations sont absentes ou non numériques.")
    if ap is None:
        issues.append("Aucune AP spécifique disponible pour cette famille.")
    elif ap<r.get("seuils_decision",{}).get("ap",0):
        issues.append(f"AP de validation sous le seuil de surveillance ({ap:.2%}).")
    count=related(a,rows)
    justification=positives or facts[:1] or ["Facteurs indisponibles"]
    level="Élevée" if len(issues)>1 or not positives else "Modérée"
    choice="ESCALADER"
    reason="Confirmer le contexte avec une seconde source avant toute intervention."
    if family=="benign" and len(factors)==3 and not positives and len(weak)>=2:
        choice="REJETER"
        reason="Classe nominale et plusieurs indicateurs dans leur plage usuelle. Proposer la clôture après contrôle humain."
    elif family in PLAYBOOK and family not in ("unknown","benign","sqli") and len(positives)>=2 and len(issues)==1 and a.get("action_proposee","").startswith("verifier"):
        choice="VALIDER"
        reason="Plusieurs dépassements concordent. Valider uniquement la vérification proposée, sans conclure à une attaque."
    evidence=svc.get("proof",{})
    proof=evidence if evidence.get("event_id")==a.get("event_id") and a.get("event_id") else {}
    decisions=[v for v in svc.get("journal",[]) if v["Objet"]==a.get("event_id")]
    trace=[
        ["Lecture de l’alerte","alertes.jsonl",a.get("event_id")],
        ["Facteurs d’origine","alertes.jsonl",len(factors)],
        ["Comparaison au p95","habituel",len(positives)],
        ["Autres alertes du même jour et de la même famille","alertes.jsonl",count],
        ["AP de validation","rapport_validation.json",ap if ap is not None else "indisponible"],
        ["Incertitude","règles locales",level],["Plan et arbitrage","règles locales",choice],
        ["Décisions de cette alerte","console /journal",len(decisions)],
        ["Reçu lié à cette alerte","console /preuve",proof.get("log_id","indisponible")]]
    plan=["Sur ce lot • Relire "+justification[0]+" et les facteurs d’origine.",
          f"Sur ce lot • Comparer les {count} autres alertes du même jour et de la même famille. Cette proximité ne démontre pas une campagne commune." if count else "Sur ce lot • Aucun autre cas comparable trouvé pour cette journée et cette famille.",
          "Sous autorisation • "+check,"Revue humaine • Documenter la conclusion dans D3. Ne déclencher aucun blocage automatique."]
    return dict(document="Aide à l’investigation • hypothèse non confirmée",generation=datetime.now(timezone.utc).isoformat(),
                modele=r.get("modele_sha256","indisponible"),original=a,hypothese=title,faits=facts,references=refs,
                indices=positives,nuances=["Pas de dépassement du p95 pour "+v for v in weak] or ["Aucun élément contradictoire établi dans les sorties disponibles."],
                faux_positif=alternative,risque="Une restriction injustifiée pourrait interrompre un accès légitime.",
                manquants=missing,incertitude=level,limites=issues+svc.get("errors",[]),plan=plan,
                recommandation=choice,motif=title+" • "+" / ".join(justification)+". "+reason+" "+" ".join(issues),
                decisions=decisions,preuve=proof,portee="L’intégrité du lot ne démontre pas une attaque. Aucune action exécutée.",
                outils=trace)


def exports(report):
    raw=json.dumps(report,ensure_ascii=False,indent=2,allow_nan=False)
    lines=["# "+report["document"]]
    for key,val in report.items():
        if key=="document":
            continue
        lines.extend(["","## "+key.replace("_"," ").capitalize(),""])
        if isinstance(val,(list,dict)):
            if isinstance(val,list) and all(isinstance(x,str) for x in val) and val:
                lines.extend("- "+item for item in val)
            else:
                lines.extend(["~~~json",json.dumps(val,ensure_ascii=False,indent=2),"~~~"])
        else:
            lines.append(str(val))
    return "\n".join(lines),raw
