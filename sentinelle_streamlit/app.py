"""Interface indépendante en lecture seule."""
import streamlit as st
import pandas as pd
import agent
import views
from data_loader import DEMO, GRAF, SOC, load, stamp, services
from components import STYLE, jump, context, human, factors, chart, kpis, BLUE, ORANGE, TEAL

PAGES=["Vue d’ensemble","Qualité des données","Threat Intelligence","Priorisation des alertes",
       "Explainable AI","Investigation Assistant","Zero-day et robustesse","Performance du modèle",
       "Décisions D1–D4","Confiance et audit","Architecture technique"]
st.set_page_config(page_title="Sentinelle | Neural_Hack",layout="wide",initial_sidebar_state="expanded")
st.markdown(STYLE,unsafe_allow_html=True)
state=st.session_state


def demo():
    state.active=DEMO
    state.nav=6
    state.pop("picker",None)


def choose():
    state.active=state.picker


def filters(data):
    with st.expander("Filtres de la file",expanded=True):
        cols=st.columns([1.2,1.35,1.65,1.15,1,1])
        for col,k,label in zip(cols,["jour","family","action_proposee","revue"],["Jour UTC","Famille","Action","Décision"]):
            v=col.selectbox(label,["Tous"]+sorted(data[k].dropna().unique().tolist()))
            if v!="Tous":
                data=data[data[k]==v]
        score=cols[4].number_input("Score min.",0.,1.,step=.05)
        rank=cols[5].number_input("Priorité min.",0.,step=.1)
    return data[(data.score>=score)&(data.priority>=rank)]


def prioritization(data,r):
    left,right=st.columns([1.2,1])
    with left:
        views.coverage(r)
    with right:
        st.markdown("### Une file diversifiée")
        st.write(f"Budget de **{r['seuils_decision']['budget']} alertes par jour**. Les répétitions d’une campagne peuvent occuper toute la file.")
        st.caption("Score · suspicion relative. Famille · hypothèse. Priorité · ordre de revue après diversification. Le rang journalier ne change pas avec les filtres.")
        jump("Explorer le dossier sélectionné",5,True)
    data=filters(data)
    if data.empty:
        st.warning("Aucun résultat pour ces filtres.")
        return
    total=(len(data)+24)//25
    a,b=st.columns([1,5])
    page=a.selectbox("Page",range(1,total+1))
    part=data.iloc[(page-1)*25:page*25].copy()
    b.caption(f"{len(data)} alertes • sélectionner une ligne pour ouvrir un dossier")
    event=st.dataframe(part[["rang","event_id","timestamp","family","score","priority","action_proposee","revue"]],
        column_config={"rang":"Rang","timestamp":"UTC","family":"Famille","score":st.column_config.NumberColumn("Score",format="%.6f"),"priority":st.column_config.NumberColumn("Priorité",format="%.5f"),"action_proposee":"Action originale","revue":"Revue"},
        hide_index=True,on_select="rerun",selection_mode="single-row",width="stretch",height=360,key=f"queue{part.index[0]}-{len(part)}")
    if event.selection.rows and event.selection.rows[0]<len(part):
        state.active=part.iloc[event.selection.rows[0]].event_id
    selected=state.active
    if selected not in data.event_id.values:
        selected=data.iloc[0].event_id
        state.active=selected
    alert=rows[selected]
    analysis=agent.review(alert,rows,r,svc)
    st.markdown("### "+selected+"  /  "+alert["family"])
    cols=st.columns(3)
    with cols[0]:jump("Afficher les facteurs",5)
    with cols[1]:jump("Ouvrir l’investigation",6,True)
    with cols[2]:jump("Voir la preuve et l’audit",10)
    left,right=st.columns(2)
    with left:factors(alert,analysis,False)
    with right:
        st.info(analysis["recommandation"]+" • "+analysis["motif"])
        human(analysis)
        st.caption("Preuve liée • "+analysis["preuve"].get("log_id","indisponible"))


def investigate(a,rep):
    context(a)
    st.caption("SENTINELLE — Investigation & Recommendation Agent   /   Règles locales   /   Lecture seule")
    mode=st.radio("Outils",["Analyser","Facteurs","Faux positifs","Plan","Recommander","Preuves","Rapport"],horizontal=True,label_visibility="collapsed")
    if mode=="Rapport":
        md,raw=agent.exports(rep)
        c1,c2=st.columns(2)
        c1.download_button("Télécharger le rapport Markdown",md,"investigation.md","text/markdown",width="stretch")
        c2.download_button("Télécharger le rapport JSON",raw,"investigation.json","application/json",width="stretch")
        st.caption("Aide à l’investigation. Les exports contiennent le motif et le pseudonyme si disponibles. Conserver localement.")
        st.json(rep,expanded=False)
    elif mode=="Facteurs":
        factors(a,rep)
    elif mode=="Preuves":
        views.proof(rep,svc)
    elif mode=="Plan":
        views.plan(rep)
    elif mode=="Faux positifs":
        views.doubts(rep)
        st.write(rep["risque"])
    else:
        left,right=st.columns([1.05,1])
        with left:
            st.subheader("Analyse des observations")
            for fact in rep["faits"]:st.write("• "+fact)
            for item in rep["indices"]:st.info(item)
            views.doubts(rep)
            with st.expander("Explications originales"):factors(a,rep,False)
        with right:
            st.subheader("Recommandation complémentaire")
            st.warning(rep["recommandation"]+"  /  "+rep["hypothese"])
            st.write(rep["motif"])
            if mode=="Recommander":st.write(rep["risque"])
            views.plan(rep)
            human(rep)
            st.caption("Référence du log • "+rep["preuve"].get("log_id","indisponible"))
    with st.expander("Historique des outils et des sources"):
        st.table(pd.DataFrame([[str(x) for x in row] for row in rep["outils"]],columns=["Outil","Source","Résultat"]))


with st.sidebar:
    st.markdown('<div class="kicker">NEURAL_HACK</div><div style="font-size:21px;font-weight:750;letter-spacing:1px;white-space:nowrap">SENTINELLE</div>',unsafe_allow_html=True)
    st.caption("Security Intelligence & Investigation Platform")
    page=st.radio("Navigation",range(1,12),format_func=lambda v:f"{v:02}   {PAGES[v-1]}",key="nav",label_visibility="collapsed")
    st.divider()
    st.link_button("Console officielle",SOC,width="stretch")
    st.link_button("Grafana",GRAF+"/d/neural-sentinelle",width="stretch")
    if st.button("Actualiser les services",width="stretch"):
        services.clear()
try:
    q,r,df,rows,counts,hist,ctx=load(stamp())
    svc=services(ctx)
    opinions={v["Objet"]:v["Décision"].upper() for v in reversed(svc["journal"])}
    df["revue"]=df.event_id.map(opinions).fillna("Indisponible" if any("Console" in e or "journal" in e for e in svc["errors"]) else "Sans décision")
    if state.get("active") not in rows:state.active=DEMO if DEMO in rows else next(iter(rows),None)
    st.markdown(f'<div class="kicker">SOC   /   {page:02}     ·     LOT {ctx[:10].upper()}     ·     LECTURE SEULE</div>',unsafe_allow_html=True)
    top,button=st.columns([3,1])
    top.title(PAGES[page-1])
    if DEMO in rows:button.button("Investiguer le cas SQL",on_click=demo,width="stretch",type="primary")
    st.caption(f"Lot sans étiquettes   /   {df.jour.min()} — {df.jour.max()} UTC     •     Validation étiquetée du {r['periode_validation']}")
    for error in svc["errors"]:st.warning(error)
    if page in (5,6,10):
        if not rows:
            st.info("Aucune alerte dans cette file.")
            st.stop()
        if state.get("picker")!=state.active:state.picker=state.active
        st.selectbox("Dossier actif",list(rows),key="picker",on_change=choose,format_func=lambda k:k+"   ·   "+rows[k]["family"]+"   ·   "+rows[k]["timestamp"])
        a=rows[state.active]
        rep=agent.review(a,rows,r,svc)
        if page==5:
            context(a)
            st.info(a.get("pourquoi","Justification indisponible"))
            left,right=st.columns([1.25,1])
            with left:factors(a,rep)
            with right:
                jump("Transmettre à l’agent",6,True)
                views.doubts(rep)
                st.caption("Les impacts mesurent une baisse de score lors de la substitution d’une variable. Ils ne sont ni additifs ni causaux.")
                human(rep)
        elif page==6:investigate(a,rep)
        else:views.proof(rep,svc)
    elif page==1:views.overview(q,r,df,counts,svc)
    elif page==2:views.quality(q,r)
    elif page==3:views.threat(df,counts,hist,filters)
    elif page==4:prioritization(df,r)
    elif page==7:views.robustness(r)
    elif page==8:views.performance(r)
    elif page==9:views.boards(svc)
    elif page==11:views.architecture(r)
except (OSError,KeyError,ValueError,TypeError,AttributeError,IndexError,ZeroDivisionError) as exc:
    st.error("Lecture incomplète. Vérifiez HK_RESULTATS et les quatre sorties du même lot. Aucun chiffre de remplacement ne sera utilisé.")
    st.caption(type(exc).__name__)
