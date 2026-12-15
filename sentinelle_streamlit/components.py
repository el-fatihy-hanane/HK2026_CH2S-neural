import streamlit as st
import plotly.graph_objects as go
from html import escape
from urllib.parse import urlencode
from data_loader import SOC

BLUE="#69AEFF"
TEAL="#4DDBC2"
ORANGE="#F7B955"
RED="#FA8082"
STYLE="""<style>
.stApp{font-family:Segoe UI,system-ui,sans-serif}
[data-testid=stHeader]{background:transparent}
[data-testid=stMainBlockContainer]{max-width:1660px;padding:2.1rem 3.2rem 4rem}
[data-testid=stSidebar]{min-width:310px;background:#0e1728;border-right:1px solid #23334b}
[data-testid=stSidebarUserContent]{padding:1.65rem .8rem 1rem}
[data-testid=stSidebar] [role=radiogroup]{gap:3px}
[data-testid=stSidebar] [role=radiogroup] label{border-radius:7px;padding:7px 5px;width:100%}
[data-testid=stSidebar] [role=radiogroup] label:has(:checked){background:#19365a;box-shadow:inset 3px 0 #69aeff}
[data-testid=stSidebar] [role=radiogroup] label>div:first-child{display:none}
[data-testid=stSidebar] [role=radiogroup] p{font-size:14px}
h1{font-size:2.1rem!important;letter-spacing:-.8px;padding:2px 0 5px!important}
h2,h3{letter-spacing:-.3px}
h3{font-size:1.13rem!important;padding:4px 0!important}
.kicker{font-size:13px;font-weight:700;letter-spacing:1.8px;color:#8fbdf6}
.kpi{background:#131e30;border:1px solid #293a53;padding:15px 18px;border-radius:11px;height:100%;overflow-wrap:anywhere}
.kpi span{font-size:14px;color:#bbcadc}.kpi b{display:block;font-size:clamp(20px,1.7vw,30px);font-variant-numeric:tabular-nums}
[data-testid=stCaptionContainer] p{color:#adbed6;font-size:14px}
[data-testid=stVerticalBlockBorderWrapper]{border-color:#273751}
[data-testid=stBaseButton-primary]{color:#081427!important;font-weight:650}
@media(max-width:900px){[data-testid=stMainBlockContainer]{padding:3rem 1.1rem}}
</style>"""


def number(x):
    return f"{x:,}".replace(","," ") if isinstance(x,int) else str(x)


def pct(x):
    return f"{x:.2%}".replace(".",",")


def kpis(*items):
    for col,(label,val,*tone) in zip(st.columns(len(items)),items):
        col.markdown(f'<div class="kpi"><span>{escape(label)}</span><b style="color:{tone[0] if tone else "#F1F5F9"}">{escape(number(val))}</b></div>',unsafe_allow_html=True)


def chart(title,data,secondary=None,legend=("Sentinelle","Baseline"),height=260,unit="",vertical=False,color=BLUE):
    st.subheader(title)
    if not data:
        st.caption("Aucune observation disponible.")
        return
    fig=go.Figure()
    for i,series in enumerate((data,secondary)):
        if series is None:
            continue
        names=list(data)
        values=[series.get(k,0) for k in names]
        fig.add_bar(x=names if vertical else values,y=values if vertical else names,
                    name=legend[i],marker_color=("#8392AD" if i else color),
                    orientation="v" if vertical else "h",text=[f"{v:,.2f}".rstrip("0").rstrip(".").replace(","," ")+unit for v in values],
                    textposition="auto",textfont_size=14,hovertemplate="%{y} · %{x}<extra></extra>")
    fig.update_layout(height=height,margin=dict(t=12,b=10,r=16,l=4),paper_bgcolor="rgba(0,0,0,0)",plot_bgcolor="rgba(0,0,0,0)",
        showlegend=secondary is not None,font=dict(family="Segoe UI, sans-serif",size=14,color="#D7E2F2"),
        legend=dict(orientation="h",y=-.12),bargap=.28,uniformtext_minsize=11,uniformtext_mode="hide")
    fig.update_xaxes(gridcolor="#23324A",automargin=True,type="category" if vertical else "linear")
    fig.update_yaxes(gridcolor="#23324A",automargin=True,autorange=True if vertical else "reversed")
    st.plotly_chart(fig,theme=None,width="stretch",config={"displaylogo":False,"displayModeBar":False},key=title)


def go_page(page):
    st.session_state.nav=page


def jump(label,page,primary=False):
    st.button(label,on_click=go_page,args=(page,),type="primary" if primary else "secondary",width="stretch")


def context(a):
    st.caption(f"{a['event_id']}   /   {a['timestamp']}   /   UTC")
    kpis(("Famille prédite",a["family"],BLUE),("Score original",f"{a['score']:.6f}"),("Priorité",f"{a['priority']:.5f}"),("Action initiale",a.get("action_proposee","—"),ORANGE))


def human(report):
    st.subheader("Décision humaine enregistrée")
    if not report["decisions"]:
        st.caption("Aucune décision disponible pour cette alerte dans le lot consulté.")
    for d in report["decisions"]:
        st.info(f"{d['Décision'].upper()}  ·  {d['Auteur']}  /  n° {d['N°']}")
        st.write(d["Motif"])
        st.caption(d["UTC"]+" · SHA-256 abrégé "+d["SHA-256 abrégé"])
    st.link_button("Ouvrir D3 dans la console officielle",SOC+"/alerte?"+urlencode({"id":report["original"]["event_id"]}))


def factors(a,report,full=True):
    if not a.get("facteurs"):
        st.warning("Les facteurs ne sont pas disponibles.")
    for i,(f,ref) in enumerate(zip(a.get("facteurs",[]),report["references"]),1):
        with st.container(border=True):
            st.markdown(f"**{i:02}**  ·  **{ref['variable']}**")
            st.write(f.get("phrase","Phrase indisponible"))
            gain=f.get("impact")
            text=f"Observé {f.get('valeur','—')}   /   Habituel {f.get('habituel','—')}"
            if gain is not None:
                text+=f"   /   Impact {gain}"
            st.caption(text)
            if ref["rapport"] is not None:
                st.markdown(f"**{ref['rapport']:.2f} × le p95**".replace(".",","))
                if full:
                    chart("Référence et observation · "+str(i),{"p95":ref["p95"],"Mesure":ref["observation"]},height=126,color=TEAL)
