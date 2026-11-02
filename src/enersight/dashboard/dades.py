"""
EnerSight · M6 — Capa de dades del tauler
=========================================
Responsable: Ainoa Piudo Cabello (tasca 3.4.1)

Funcions sense dependència de Streamlit (així es poden provar amb pytest) que
llegeixen les sortides del pipeline i preparen les dades que mostra el tauler.
El tauler NOMÉS llegeix el volum de dades compartit: no entrena ni modifica res
(contenidor 'enersight-dashboard', Taula 13 de la memòria).
"""

# Permet escriure anotacions de tipus modernes (p. ex. "pd.DataFrame") sense problemes.
from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path

import pandas as pd

# Config: classe que llegeix config.yaml. Les altres tres funcions ens les dona
# el mòdul comú d'emmagatzematge (llegir/escriure taules i consultar SQLite).
from ..comu.config import Config
from ..comu.emmagatzematge import existeix_taula, llegir_sql, llegir_taula


# 1. Paquet amb totes les dades que necessita el tauler

@dataclass
class DadesTauler:
    """Una 'caixa' que agrupa tot el que llegim del pipeline, perquè el tauler
    pugui rebre-ho tot junt amb una sola crida."""
    buildings: pd.DataFrame        # llista d'edificis (id, ús principal, lloc...)
    prediccions: pd.DataFrame      # consum real i predit, hora a hora
    sigma: pd.DataFrame            # taula de sigma (desviació), base de les alertes
    resum_prova: pd.DataFrame      # resum dels resultats sobre el conjunt de prova
    metriques: pd.DataFrame        # mètriques d'error de cada model per edifici
    informe_neteja: pd.DataFrame   # què s'ha netejat de les dades (pestanya Qualitat)
    validacio_md: str              # text de validació de variables (Markdown)
    model_seleccionat: str         # nom del model que el pipeline ha triat



# 2. Comprovar i carregar les dades

def dades_disponibles(cfg: Config) -> bool:
    """Diu si el pipeline ja ha generat els fitxers mínims. Si no, el tauler
    pot mostrar un avís en lloc de petar."""
    proc = cfg.ruta("dades_processades")   # carpeta amb dades processades (de config.yaml)
    return existeix_taula(proc / "predictions.parquet") and (cfg.ruta("informes") / "seleccio_model.json").exists()


def carregar_dades(cfg: Config) -> DadesTauler:
    """Llegeix tots els fitxers del pipeline i els retorna dins un DadesTauler."""
    proc, inf = cfg.ruta("dades_processades"), cfg.ruta("informes")
    # Fitxer JSON que indica quin model ha guanyat.
    seleccio = json.loads((inf / "seleccio_model.json").read_text(encoding="utf-8"))
    validacio = inf / "validacio_variables.md"
    return DadesTauler(
        # Edificis: consulta SQL a la base de dades SQLite.
        buildings=llegir_sql("SELECT * FROM buildings ORDER BY building_id", cfg.ruta("sqlite")),
        # Prediccions: taula en format parquet (té columna de data 'timestamp').
        prediccions=llegir_taula(proc / "predictions.parquet"),
        # Sigma no té columna de data, per això columnes_data=() (cap columna a convertir).
        sigma=llegir_taula(proc / "sigma.parquet", columnes_data=()),
        # Aquests tres són CSV normals.
        resum_prova=pd.read_csv(inf / "resum_prova.csv"),
        metriques=pd.read_csv(inf / "metriques_per_edifici.csv"),
        informe_neteja=pd.read_csv(inf / "informe_neteja.csv"),
        # El text de validació és opcional: si no existeix, text buit.
        validacio_md=validacio.read_text(encoding="utf-8") if validacio.exists() else "",
        model_seleccionat=seleccio["model_seleccionat"],
    )


# 3. Preparar les dades per mostrar-les

def etiqueta_edifici(fila: pd.Series) -> str:
    """Text que es mostra al selector: 'ED-004 · Education · lloc Rat'."""
    return f"{fila['building_id']} · {fila['us_principal']} · lloc {fila['site_id']}"


def filtrar_prediccions(pred: pd.DataFrame, edifici: str, model: str, inici, fi, conjunt: str = "prova") -> pd.DataFrame:
    """Es queda només amb les files d'un edifici, un model, un conjunt
    ('prova' per defecte) i un interval de dates."""
    mascara = (
        (pred["building_id"] == edifici) & (pred["model"] == model) & (pred["conjunt"] == conjunt)
        & (pred["timestamp"] >= pd.Timestamp(inici))
        # + 1 dia perquè l'últim dia triat s'inclogui sencer (fins a les 23:00).
        & (pred["timestamp"] < pd.Timestamp(fi) + pd.Timedelta(days=1))
    )
    return pred.loc[mascara].sort_values("timestamp")   # ordenat per hora


def indicadors(serie: pd.DataFrame, alertes: pd.DataFrame) -> dict:
    """Indicadors clau (KPI) de la capçalera del tauler."""
    real, predit = float(serie["real"].sum()), float(serie["prediccio"].sum())
    return {
        "consum_real_kwh": real,
        "consum_predit_kwh": predit,
        # Desviació en %: positiva si s'ha consumit més del previst.
        # Si predit és 0 es retorna 0 per no dividir per zero.
        "desviacio_pct": 100 * (real - predit) / predit if predit else 0.0,
        # Comptem alertes de cada gravetat (0 si no n'hi ha cap).
        "alertes_atencio": int((alertes["gravetat"] == "atencio").sum()) if len(alertes) else 0,
        "alertes_critiques": int((alertes["gravetat"] == "critica").sum()) if len(alertes) else 0,
    }


def alertes_en_periode(alertes: pd.DataFrame, inici, fi) -> pd.DataFrame:
    """Alertes que cauen (encara que sigui en part) dins de l'interval triat."""
    if alertes.empty:
        return alertes
    fi_dia = pd.Timestamp(fi) + pd.Timedelta(days=1)
    # Una alerta compta si acaba després de l'inici i comença abans del final.
    return alertes[(alertes["fi"] >= pd.Timestamp(inici)) & (alertes["inici"] < fi_dia)]


def taula_alertes_presentacio(alertes: pd.DataFrame, buildings: pd.DataFrame) -> pd.DataFrame:
    """Format llegible per a un usuari no tècnic (RNF04)."""
    # Sense alertes: taula buida però amb les columnes, perquè el tauler es vegi bé.
    if alertes.empty:
        return pd.DataFrame(columns=["Edifici", "Ús", "Inici", "Fi", "Hores", "Gravetat", "Tipus", "Desviació màx. (σ)", "Energia (kWh)"])
    # Afegim l'ús principal de cada edifici (unint amb la taula d'edificis).
    t = alertes.merge(buildings[["building_id", "us_principal"]], on="building_id", how="left")
    return pd.DataFrame({
        "Edifici": t["building_id"],
        "Ús": t["us_principal"],
        "Inici": t["inici"].dt.strftime("%d/%m/%Y %H:%M"),   # data en format dia/mes/any
        "Fi": t["fi"].dt.strftime("%d/%m/%Y %H:%M"),
        "Hores": t["hores"],
        # Paraules i icones en lloc dels codis interns:
        "Gravetat": t["gravetat"].map({"atencio": "🟠 Atenció", "critica": "🔴 Crítica"}),
        "Tipus": t["signe"].map({"exces": "Excés de consum", "defecte": "Consum inferior"}),
        "Desviació màx. (σ)": t["desviacio_max_sigma"].round(1),   # 1 decimal
        "Energia (kWh)": t["exces_kwh"].round(1),
    })