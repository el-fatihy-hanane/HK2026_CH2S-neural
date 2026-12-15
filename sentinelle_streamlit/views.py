import pandas as pd
import streamlit as st
from components import kpis, chart, human, jump, pct, BLUE, TEAL, ORANGE, RED
from data_loader import SOC, ZIP, SUB


def bars(title,series,**options):
    chart(title,series.value_counts().to_dict(),**options)


def compare(r):
    keys=["map_familles_connues","f1_macro","rappel_campagnes_budget"]
    def vals(m):
        return {label:100*m[k] for label,k in zip(["mAP","F1 macro","Campagnes"],keys)}
    chart("Validation  /  référence et hybride",vals(r),vals(r["baseline"]),unit=" %",height=245)


def coverage(r):
    n=r["analyse_budget"]["campagnes"]
    chart(f"Campagnes vues sur {n}  /  validation",{"Baseline":round(n*r["baseline"]["rappel_campagnes_budget"]),
        "Score seul":round(n*r["ablation"]["sans_diversification"]["rappel_campagnes_budget"]),
        "Diversification":r["analyse_budget"]["vues"]},color=TEAL,height=190)


def overview(q,r,d,c,svc):
    n=q["evenements_uniques"]
    kpis(("Événements uniques",n),("Prédits suspects",n-c.get("benign",0),ORANGE),("Inconnus",c.get("unknown",0)),("Alertes à la sélection",len(d),BLUE))
    kpis(("mAP · validation",pct(r["map_familles_connues"]),TEAL),("F1 macro",pct(r["f1_macro"])),("Campagnes retrouvées",pct(r["rappel_campagnes_budget"])),("Budget quotidien",r["seuils_decision"]["budget"]))
    l,t=st.columns(2)
    with l:
        with st.container(border=True):compare(r)
    with t:
        with st.container(border=True):chart("Alertes par jour  /  UTC",d.jour.value_counts().sort_index().to_dict(),vertical=True,height=245)
    if svc["boards"]:
        for col,item in zip(st.columns(len(svc["boards"])),svc["boards"]):
            with col:
                with st.container(border=True):
                    st.caption(item["code"]+"  /  "+item["title"])
                    st.markdown("**"+item["choice"]+"**")
    jump("Explorer les priorités",4,True)
    st.caption(f"{q['lignes_lues']:,} lignes reçues  ·  {q['doublons_supprimes']:,} doublons retirés  ·  {q['motif']}")
    l,t=st.columns(2)
    with l:chart("Prédictions par famille",c,height=330)
    with t:bars("Actions originales",d.action_proposee,height=330)
    resources(r)
    st.caption("Sources locales • predictions.csv · alertes.jsonl · qualite.json · rapport_validation.json · console officielle")


def quality(q,r):
    n=q["evenements_uniques"]
    cols=["horodatages_irrecuperables","ip_invalides","octets_invalides"]
    kpis(("Lignes",q["lignes_lues"]),("Événements",n),("Doublons",q["doublons_supprimes"]),("Part des copies",pct(q["doublons_supprimes"]/q["lignes_lues"])))
    st.info("D1  /  "+q["decision"].replace("_"," ").capitalize()+"   ·   "+q["motif"])
    kpis(*[(label,f"{q[k]:,}  ·  {pct(q[k]/n)}",ORANGE) for label,k in zip(["Dates perdues","IP invalides","Octets HTTP invalides"],cols)])
    collectors=pd.DataFrame(q["par_collecteur"]).T
    chart("Défauts par collecteur  /  effectifs",collectors[cols[0]].to_dict(),collectors[cols[1]].to_dict(),("Dates","Adresses"))
    st.dataframe(collectors[["lignes"]+cols],width="stretch")
    with st.expander("Tous les compteurs de qualité"):st.dataframe(collectors.T,width="stretch")
    st.write("Sept premiers jours harmonisés. Dates ISO, epoch ou civiles de Paris converties en UTC avec changement d’heure. Les dates perdues sont exclues du budget. Une copie valide peut restaurer une valeur avant dédoublonnage.")
    st.write("IPv4 normalisées avant regroupement. Conversion des kB décimaux et des durées DB en millisecondes. Volumes sentinelles exclus. Les trois taux ont pour dénominateur les événements uniques.")
    train=r["qualite_train"]
    st.caption(f"Apprentissage uniquement • {train['familles_corrigees']:,} libellés harmonisés et {train['contradictions']:,} contradictions exclues.")


def threat(d,c,hist,filters):
    kpis(("Nominaux",c.get("benign",0)),("Familles connues",sum(v for k,v in c.items() if k not in ("unknown","benign"))),("Inconnus",c.get("unknown",0),ORANGE))
    left,right=st.columns(2)
    with left:chart("Lot complet  /  familles prédites",c,height=325)
    with right:chart("Scores du lot  /  bornes basses",dict(zip([f"{i/len(hist):.2f}" for i in range(len(hist))],hist.tolist())),vertical=True,height=325)
    st.caption("Les filtres ci-dessous et les dates concernent uniquement les alertes sélectionnées dans alertes.jsonl.")
    f=filters(d)
    if f.empty:
        st.info("Aucune alerte correspondante.")
        return
    left,right=st.columns(2)
    with left:
        bars("Familles dans la file",f.family)
        chart("Journées UTC",f.jour.value_counts().sort_index().to_dict(),vertical=True)
    with right:
        bars("Actions proposées",f.action_proposee)
        bars("Priorités par tranche",pd.cut(f.priority,8).astype(str).sort_values())


def doubts(rep):
    st.subheader("Incertitude  /  "+rep["incertitude"])
    for text in rep["limites"]+rep["nuances"]:st.caption(text)
    st.write("**Explication légitime possible** · "+rep["faux_positif"])
    st.write("**À obtenir** · "+rep["manquants"])
    st.caption("Une anomalie ne confirme pas une attaque. Appréciation qualitative, sans probabilité calculée.")


def plan(rep):
    st.subheader("Plan d’investigation")
    for i,text in enumerate(rep["plan"],1):
        st.write(f"**{i:02}**   {text}")


def robustness(r):
    st.info("Expériences locales avec famille retirée et simulations contrôlées. Aucun résultat du jeu privé.")
    for col,(k,m) in zip(st.columns(2),r["familles_retirees"].items()):
        with col:
            with st.container(border=True):
                st.subheader(k+" retirée de l’apprentissage")
                kpis(("Classés unknown",pct(m["rappel_unknown"]),ORANGE),("Campagnes vues",f"{m['vues']} / {m['campagnes']}"))
                st.caption(f"{m['inconnus']} événements inconnus sur {m['evenements']} · les campagnes peuvent être vues avec une autre attribution.")
    base=r["robustesse"]["original"]["map"]
    values={k.replace("_"," "):100*v["map"] for k,v in r["robustesse"].items()}
    left,right=st.columns(2)
    with left:chart("mAP simulée",values,unit=" %")
    with right:chart("Perte en points de mAP",{k:100*base-v for k,v in values.items()},color=ORANGE)
    st.write("Les adresses manquantes affaiblissent les regroupements. Une injection SQL inédite est difficile à distinguer des recherches légitimes. Les exports planifiés peuvent imiter une extraction.")


def resources(r):
    kpis(("Entraînement",f"{r['temps_train_s']:.2f} s"),("Prédiction · 4 jours",f"{r['temps_predict_s']:.2f} s"),
         ("Pic RSS",f"{r['memoire_max_mo']:,.0f} Mio"),("Écart de mAP",f"{r['reproductibilite_ecart_map']:.5f}"))


def performance(r):
    resources(r)
    limits=r["seuils_decision"]
    ab=r["analyse_budget"]
    def rates(k):return {f:100*v for f,v in r[k].items()}
    left,right=st.columns(2)
    with left:
        chart("Mesures par famille",rates("ap_par_famille"),rates("f1_familles"),("AP","F1"),height=365,unit=" %")
        compare(r)
        chart("Temps et plafonds en secondes",{"Train":r["temps_train_s"],"4 jours":r["temps_predict_s"],"1 jour":r["ressources"]["unjour"]["seconds"]},{"Train":limits["train_s"],"4 jours":limits["prediction_s"],"1 jour":limits["prediction_s"]},("Mesure","Limite"))
    with right:
        coverage(r)
        bars_fp=ab["repartition_fp"]
        chart("Faux positifs par attribution",bars_fp,color=ORANGE,height=280)
        total=limits["budget"]*len(ab["campagnes_par_jour"])
        st.write(f"**{pct(ab['faux_positifs']/ab['legitimes'])}** des {ab['legitimes']:,} événements légitimes sont signalés. **{pct(ab['legitimes_budget']/total)}** des {total} alertes de validation sont étiquetées légitimes.")
        st.warning("AP sous le seuil de "+pct(limits["ap"])+" • "+", ".join(k for k,v in r["ap_par_famille"].items() if v<limits["ap"]))
        st.caption(f"Limite mémoire {limits['memoire_mio']} Mio · écart maximal {limits['repro']} · prédiction sur un jour {r['ressources']['unjour']['seconds']} s")
        for name,path in [("Modèle",SUB/"model.joblib"),("Livraison ZIP",ZIP)]:
            st.caption(name+" · "+(f"{path.stat().st_size/1e6:.2f} Mo" if path.exists() else "fichier local absent"))


def boards(svc):
    st.caption("Propositions lues dans la console officielle. Seule cette console peut inscrire une décision.")
    if not svc["boards"]:st.warning("Tableaux indisponibles pour ce lot.")
    for i,item in enumerate(svc["boards"]):
        with st.container(border=True):
            st.subheader(item["code"]+"  /  "+item["title"])
            st.write(item["question"])
            left,right=st.columns([1.3,1])
            left.table(pd.DataFrame(item["metrics"],columns=["Indicateur","Valeur","Référence"]))
            right.info(item["choice"]+" · "+item["reason"])
            for decision in [x for x in svc["journal"] if x["Tableau"]==item["code"]][:3]:
                right.write(decision["Décision"].upper()+" · "+decision["Auteur"]+" · "+decision["UTC"])
            right.link_button("Ouvrir "+item["code"],SOC+("/alertes" if i==2 else "/"))


def proof(rep,svc):
    st.info("Ingestion de démonstration postérieure aux événements historiques. Lecture du reçu de phase 1, sans nouveau calcul cryptographique.")
    left,right=st.columns(2)
    with left:
        st.subheader("Preuve associée au dossier")
        if rep["preuve"]:
            for key,value in rep["preuve"].items():
                st.write("**"+key.replace("_"," ")+"**  ·  "+str(value))
        else:
            st.warning("Aucun reçu directement rattaché à cette alerte.")
        st.link_button("Consulter la preuve officielle",SOC+"/preuve")
    with right:
        human(rep)
        st.link_button("Journal des décisions",SOC+"/journal")
        st.caption(rep["portee"])
        if svc["journal"]:
            st.dataframe(pd.DataFrame(svc["journal"])[["UTC","Objet","Décision","SHA-256 abrégé"]],hide_index=True)


def architecture(r):
    groups=[
        ("01   /   Chaîne officielle",BLUE,[("HTTP · SSH · DB","Normalisation, dates UTC, fusion des doubles."),
            (str(len(r["variables"]))+" variables","Comptes, routes, volumes et fenêtres UTC."),
            ("HistGradientBoostingClassifier","67 % du risque connu, détection binaire."),
            ("ExtraTreesClassifier","33 % du risque connu et attribution de la famille."),
            ("Profils statistiques","Extrêmes par source et anomalie unknown si la famille est incertaine.")]),
        ("02   /   Priorisation et extension",TEAL,[("Score et famille","Risque relatif ajusté par famille, non probabiliste."),
            ("Priorité","Diversification de la file de revue."),
            ("Explication originale","Trois effets de substitution et action initiale."),
            ("Streamlit","Lecture des quatre sorties et de la console."),
            ("Agent local","Règles déterministes, hypothèses, limites, plan et exports.")]),
        ("03   /   Décision et confiance",ORANGE,[("Analyste","Examine les éléments disponibles."),
            ("Console D3","Valider, rejeter ou escalader avec motif."),
            ("PostgreSQL","Journal en ajout seul et chaînage SHA-256."),
            ("Pont de démonstration","Signature P-256, travail vérifié et réplication."),
            ("Contrôle d’intégrité","Merkle, chaîne de garde et audit du lot transformé.")])]
    for col,(label,color,nodes) in zip(st.columns(3),groups):
        with col:
            st.subheader(label)
            for i,(name,desc) in enumerate(nodes,1):
                st.markdown(f'<div class="kpi" style="border-left:3px solid {color}"><strong>{i:02} · {name}</strong><br><span>{desc}</span></div>',unsafe_allow_html=True)
    with st.expander("Inventaire du modèle"):st.write(" · ".join(r["variables"]))
