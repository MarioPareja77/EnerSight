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
    Pestanya 2    : taula d'alertes de tots els edificis + exportació CSV (RF12)
    Pestanya 3    : comparació de models i compliment ASHRAE G14 (RF06)
    Pestanya 4    : qualitat de dades (informe de neteja i validació)
"""

# Permet fer servir anotacions de tipus modernes. Ara mateix no se'n fa servir cap,
# però és una pràctica habitual al començament dels mòduls.
from __future__ import annotations

import sys
from pathlib import Path

import streamlit as st

# Afegeix la carpeta `src` als llocs on Python busca paquets. Així `streamlit run`
# troba el paquet `enersight` sense haver-lo d'instal·lar.
# (__file__ és aquest fitxer; parents[2] puja de dashboard -> enersight -> src.)
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

# Funció que llegeix el fitxer config.yaml. L'import va després del
# sys.path.insert, per això `noqa: E402` (diu a l'editor que no ho marqui com a error).
from enersight.comu.config import carregar_config  # noqa: E402

# Carrega la configuració del projecte (config.yaml) en un objecte.
cfg = carregar_config()

# Ajusta la pàgina: títol de la pestanya del navegador, icona i disseny a tota l'amplada.
# Ha de ser la primera ordre de Streamlit del programa.
st.set_page_config(page_title="EnerSight", page_icon="⚡", layout="wide")

# Títol gran de la pàgina, llegit del bloc `tauler` de config.yaml.
st.title(cfg["tauler"]["titol"])

# ---------------------------------------------------------------- barra lateral
# `with st.sidebar:` posa tot el que hi ha a dins a la barra lateral esquerra.
with st.sidebar:
    st.header("Filtres")                     # capçalera de la secció de filtres
    st.header("Sensibilitat de les alertes")  # capçalera dels controls d'alertes (RF11)
    # Encara no hi ha controls: s'hi afegiran més endavant.

# Crea quatre pestanyes. Cada variable (tab1..tab4) servirà més endavant per
# omplir-la amb `with tab1:` i posar-hi gràfics i taules. Ara mateix només es crea la pestanya, sense contingut.
tab1, tab2, tab3, tab4 = st.tabs(["📈 Consum i predicció", "🚨 Alertes", "🧠 Models", "🧹 Qualitat de dades"])

# Text petit a sota de la barra lateral amb la versió, llegida del config.yaml.
st.sidebar.caption(f"EnerSight v{cfg.get('versio')} · DataMakers · IOC")