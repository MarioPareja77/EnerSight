"""
EnerSight · M6 — Tauler de control (aplicació Streamlit)
========================================================
Responsable: Ainoa Piudo Cabello (tasca 3.4.1 · requisits RF10, RF11 i RF12)

Execució:
    streamlit run src/enersight/dashboard/app.py            (local)
    docker compose up -d dashboard                          (VM, port 8501)

Estructura (disseny de la tasca 2.3):
    Barra lateral : edifici, període, model i sensibilitat de les alertes (RF11)
    Pestanya 1    : indicadors + gràfic real vs. predicció + residu (RF10)
    Pestanya 2    : taula d'alertes filtrable per gravetat i edifici + exportació CSV (RF12)
    Pestanya 3    : comparació de models i compliment ASHRAE G14 (RF06)
    Pestanya 4    : qualitat de dades (informe de neteja i validació)

Les alertes es recalculen en viu amb els llindars triats a la barra lateral,
fent servir la mateixa funció que el pipeline (alertes/deteccio.py).
"""

from __future__ import annotations

import sys
from pathlib import Path

import pandas as pd
import streamlit as st

# Permet executar `streamlit run` sense instal·lar el paquet.
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from enersight.alertes.deteccio import afegir_z, detectar_alertes  # noqa: E402
from enersight.comu.config import carregar_config  # noqa: E402
from enersight.dashboard import dades as D  # noqa: E402
from enersight.dashboard import grafics as G  # noqa: E402
from enersight.models.deriva import estat_deriva, mape_mobil  # noqa: E402

cfg = carregar_config(crear_directoris=False)
st.set_page_config(page_title="EnerSight", page_icon="⚡", layout="wide")
st.title(cfg["tauler"]["titol"])


@st.cache_data(show_spinner="Carregant dades del pipeline…")
def _carregar():
    return D.carregar_dades(cfg)


if not D.dades_disponibles(cfg):
    st.warning("Encara no hi ha resultats. Executeu primer el pipeline: `python -m enersight.pipeline`")
    st.stop()

dades = _carregar()
defecte = cfg["alertes"]

# ---------------------------------------------------------------- barra lateral
with st.sidebar:
    st.header("Filtres")
    etiquetes = {D.etiqueta_edifici(f): f["building_id"] for _, f in dades.buildings.iterrows()}
    edifici = etiquetes[st.selectbox("Edifici", list(etiquetes))]

    models = sorted(dades.prediccions["model"].unique())
    model = st.selectbox("Model", models, index=models.index(dades.model_seleccionat),
                         help=f"Model seleccionat automàticament: {dades.model_seleccionat}")

    prova = dades.prediccions[dades.prediccions["conjunt"] == "prova"]["timestamp"]
    rang = st.date_input("Període", (prova.min().date(), prova.max().date()),
                         min_value=prova.min().date(), max_value=prova.max().date())
    inici, fi = (rang if isinstance(rang, (tuple, list)) and len(rang) == 2 else (prova.min(), prova.max()))

    st.header("Sensibilitat de les alertes")
    k_at = st.slider("Llindar d'atenció (σ)", 1.5, 6.0, float(defecte["k_atencio"]), 0.5)
    d_at = st.slider("Durada mínima d'atenció (h)", 1, 12, int(defecte["durada_atencio"]))
    k_cr = st.slider("Llindar crític (σ)", 2.0, 8.0, float(defecte["k_critica"]), 0.5)
    d_cr = st.slider("Durada mínima crítica (h)", 1, 24, int(defecte["durada_critica"]))
    if k_cr < k_at:
        st.error("El llindar crític ha de ser més gran que el d'atenció.")

# Alertes recalculades amb els llindars actuals (tots els edificis, model triat).
pred_model = dades.prediccions[(dades.prediccions["model"] == model) & (dades.prediccions["conjunt"] == "prova")]
sigma = dades.sigma
alertes_totes = detectar_alertes(pred_model, sigma, k_at, d_at, k_cr, d_cr)
alertes_edifici = D.alertes_en_periode(alertes_totes[alertes_totes["building_id"] == edifici], inici, fi)

serie = afegir_z(D.filtrar_prediccions(dades.prediccions, edifici, model, inici, fi), sigma)
kpi = D.indicadors(serie, alertes_edifici)


def _num(x: float, dec: int = 0) -> str:
    """Format numèric català: punt per als milers i coma per als decimals."""
    return f"{x:,.{dec}f}".replace(",", "X").replace(".", ",").replace("X", ".")


tab1, tab2, tab3, tab4 = st.tabs(["Consum i predicció", "Alertes", "Models", "Qualitat de dades"])

with tab1:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Consum real", f"{_num(kpi['consum_real_kwh'])} kWh")
    c2.metric("Consum previst", f"{_num(kpi['consum_predit_kwh'])} kWh")
    c3.metric("Desviació", f"{'+' if kpi['desviacio_pct'] >= 0 else '−'}{_num(abs(kpi['desviacio_pct']), 1)} %")
    c4.metric("Alertes (crítiques)", f"{kpi['alertes_atencio'] + kpi['alertes_critiques']} ({kpi['alertes_critiques']})")
    st.plotly_chart(G.grafic_real_vs_prediccio(serie, alertes_edifici, f"{edifici} · model {model}"), width="stretch")
    st.caption("Franges taronja = alerta d'atenció · franges vermelles = alerta crítica")
    st.plotly_chart(G.grafic_residu(serie, k_at, k_cr), width="stretch")
    if not alertes_edifici.empty:
        st.subheader("Alertes d'aquest edifici en el període")
        st.dataframe(D.taula_alertes_presentacio(alertes_edifici, dades.buildings), hide_index=True, width="stretch")

with tab2:
    f1, f2 = st.columns(2)
    gravetats = f1.multiselect("Gravetat", ["atencio", "critica"], default=["atencio", "critica"])
    edificis_triats = f2.multiselect("Edifici", list(etiquetes), default=list(etiquetes),
                                     key="alertes_edificis", help="Per defecte es mostren tots els edificis.")
    ids_triats = [etiquetes[e] for e in edificis_triats]
    filtrades = alertes_totes[alertes_totes["gravetat"].isin(gravetats)
                              & alertes_totes["building_id"].isin(ids_triats)]
    st.write(f"**{len(filtrades)}** alertes al període de prova amb els llindars actuals.")
    st.dataframe(D.taula_alertes_presentacio(filtrades, dades.buildings), hide_index=True, width="stretch")
    st.download_button("⬇️ Exportar alertes (CSV)", filtrades.to_csv(index=False).encode("utf-8"),
                       "enersight_alertes.csv", "text/csv")

with tab3:
    st.subheader("Resum del conjunt de prova (oct–des 2017)")
    st.dataframe(dades.resum_prova, hide_index=True, width="stretch")
    st.caption("Criteri ASHRAE Guideline 14 (dades horàries): CV(RMSE) ≤ 30 % i |NMBE| ≤ 10 %. Objectiu RNF01: ≥ 70 % d'edificis.")
    st.subheader(f"Comparació de models · {edifici}")
    st.plotly_chart(G.grafic_metriques_models(dades.metriques[dades.metriques["building_id"] == edifici]), width="stretch")
    st.download_button("⬇️ Exportar mètriques (CSV)", dades.metriques.to_csv(index=False).encode("utf-8"),
                       "enersight_metriques.csv", "text/csv")

    # Seguiment de la deriva del model (TEA4 · Ainoa + Ian · apartat 3.8 de la memòria)
    cfg_deriva = cfg.get("deriva", {})
    st.subheader(f"Seguiment de la deriva · model {model}")
    estat = estat_deriva(dades.prediccions, dades.metriques, model, cfg_deriva)
    n_reentrenar = int(estat["cal_reentrenar"].sum()) if len(estat) else 0
    if n_reentrenar:
        st.warning(f"⚠️ {n_reentrenar} edifici(s) superen el llindar de MAPE mòbil: cal reentrenar el model.")
    else:
        st.success("✅ Cap edifici no supera el llindar de MAPE mòbil.")
    fila = estat[estat["building_id"] == edifici]
    if not fila.empty:
        mobil = mape_mobil(pred_model[pred_model["building_id"] == edifici],
                           int(cfg_deriva.get("finestra_dies", 30)), int(cfg_deriva.get("min_dies", 7)))
        st.plotly_chart(G.grafic_deriva(mobil, float(fila["llindar"].iloc[0]), edifici), width="stretch")
    st.dataframe(estat.rename(columns={
        "building_id": "Edifici", "dia": "Últim dia", "mape_referencia": "MAPE validació (%)",
        "mape_mobil_actual": f"MAPE mòbil {cfg_deriva.get('finestra_dies', 30)} d (%)",
        "llindar": "Llindar (%)", "cal_reentrenar": "Cal reentrenar"}).round(1), hide_index=True, width="stretch")

with tab4:
    st.subheader("Informe de neteja (M1)")
    st.dataframe(dades.informe_neteja, hide_index=True, width="stretch")
    st.subheader("Validació de variables (M3)")
    st.markdown(dades.validacio_md)

st.sidebar.caption(f"EnerSight v{cfg.get('versio')} · DataMakers · IOC")
