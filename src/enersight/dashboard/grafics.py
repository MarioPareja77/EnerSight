"""
EnerSight · M6 — Gràfics del tauler (Plotly)
============================================
Responsable: Ainoa Piudo Cabello (tasca 3.4.1)

Colors acordats al disseny del tauler (tasca 2.3):
    consum real = blau fosc · predicció = taronja discontinu
    alerta d'atenció = franja taronja clara · alerta crítica = franja vermella clara
"""

from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go

# Colors del disseny. Els dos darrers fan servir `rgba(r, g, b, opacitat)`:
# l'últim número (0.18, 0.20) és la transparència, perquè la franja es vegi
# per darrere de les línies sense tapar-les.
COLOR_REAL = "#1f3b73"                      # blau fosc: consum real
COLOR_PRED = "#e8822a"                      # taronja: predicció del model
COLOR_ATENCIO = "rgba(255, 165, 0, 0.18)"   # franja taronja clara: alerta d'atenció
COLOR_CRITICA = "rgba(220, 38, 38, 0.20)"   # franja vermella clara: alerta crítica


def _franges_alertes(fig: go.Figure, alertes: pd.DataFrame) -> None:
    """Pinta una franja vertical de color per cada alerta, dins del gràfic `fig`."""
    for _, a in alertes.iterrows():
        fig.add_vrect(
            # La franja va de l'inici de l'alerta fins al final de l'última hora
            # (per això se suma 1 hora a `fi`).
            x0=a["inici"], x1=a["fi"] + pd.Timedelta(hours=1),
            line_width=0,           # sense vora
            layer="below",          # per darrere de les línies del gràfic
            # Vermell si l'alerta és crítica; taronja en cas contrari (atenció).
            fillcolor=COLOR_CRITICA if a["gravetat"] == "critica" else COLOR_ATENCIO,
        )


def grafic_real_vs_prediccio(serie: pd.DataFrame, alertes: pd.DataFrame, titol: str = "") -> go.Figure:
    """Gràfic de línies: consum real contra predicció, amb les alertes com a franges."""
    fig = go.Figure()
    # Línia contínua blava: consum real.
    fig.add_trace(go.Scatter(x=serie["timestamp"], y=serie["real"], name="Consum real",
                             line=dict(color=COLOR_REAL, width=1.6)))
    # Línia taronja discontinua: predicció del model.
    fig.add_trace(go.Scatter(x=serie["timestamp"], y=serie["prediccio"], name="Predicció",
                             line=dict(color=COLOR_PRED, width=1.4, dash="dash")))
    # Afegeix les franges d'alerta per darrere.
    _franges_alertes(fig, alertes)
    fig.update_layout(title=titol, yaxis_title="kWh", hovermode="x unified", height=420,
                      legend=dict(orientation="h", y=1.08), margin=dict(l=10, r=10, t=50, b=10))
    return fig


def grafic_residu(serie: pd.DataFrame, k_atencio: float, k_critica: float) -> go.Figure:
    """Residu en unitats de σ amb les bandes dels llindars d'alerta."""
    # Barres: per cada hora, quantes σ s'allunya el consum real de la predicció.
    fig = go.Figure(go.Bar(x=serie["timestamp"], y=serie["z"], name="Residu (σ)", marker_color=COLOR_REAL))
    # Línies de punts als llindars: taronja = atenció, vermell = crítica.
    # Es dibuixen a +k i a −k, perquè el consum pot quedar per sobre o per sota.
    for k, color in ((k_atencio, "orange"), (k_critica, "red")):
        for signe in (1, -1):
            fig.add_hline(y=signe * k, line_dash="dot", line_color=color)
    fig.update_layout(yaxis_title="Residu / σ", height=260, margin=dict(l=10, r=10, t=20, b=10), showlegend=False)
    return fig


def grafic_metriques_models(metriques_edifici: pd.DataFrame) -> go.Figure:
    """Barres de CV(RMSE) per model d'un edifici, de millor a pitjor."""
    # Ens quedem només amb les mètriques del conjunt de prova, ordenades de millor a pitjor.
    m = metriques_edifici[metriques_edifici["conjunt"] == "prova"].sort_values("cv_rmse")
    fig = go.Figure(go.Bar(x=m["model"], y=m["cv_rmse"], marker_color=COLOR_PRED, text=m["cv_rmse"].round(1)))
    # Línia vermella al 30 %: límit del criteri ASHRAE Guideline 14.
    fig.add_hline(y=30, line_dash="dash", line_color="red", annotation_text="Límit ASHRAE 30 %")
    fig.update_layout(yaxis_title="CV(RMSE) %", height=320, margin=dict(l=10, r=10, t=20, b=10))
    return fig


def grafic_deriva(mobil: pd.DataFrame, llindar: float, titol: str = "") -> go.Figure:
    """MAPE diari i MAPE mòbil d'un edifici amb la línia del llindar de reentrenament (TEA4)."""
    fig = go.Figure()
    fig.add_trace(go.Bar(x=mobil["dia"], y=mobil["mape"], name="MAPE diari", marker_color="#C9D6E3"))
    fig.add_trace(go.Scatter(x=mobil["dia"], y=mobil["mape_mobil"], name="MAPE mòbil", mode="lines",
                             line=dict(color=COLOR_PRED, width=3)))
    fig.add_hline(y=llindar, line_dash="dash", line_color="red", annotation_text="Llindar de reentrenament")
    fig.update_layout(title=titol, yaxis_title="MAPE %", height=300, margin=dict(l=10, r=10, t=40, b=10),
                      legend=dict(orientation="h", y=-0.2))
    return fig
