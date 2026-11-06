"""Taula de variables base per edifici i hora (tasca 3.2.3, RF04).

Adaptat del prototip del grup. Les variables de nivell recent queden pendents.
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

from .calendari import variables_calendari

log = logging.getLogger(__name__)
BASE_REFRIGERACIO = 18.0
BASE_CALEFACCIO = 15.5

VARIABLES_BASE = [
    "hora", "dia_setmana", "cap_setmana", "festiu", "laborable", "mes",
    "hora_sin", "hora_cos", "dow_sin", "dow_cos", "doy_sin", "doy_cos",
    "temperatura", "humitat", "radiacio", "precipitacio",
    "cdh", "hdh", "temp_mitjana_24h",
]
VARIABLES_MODEL = VARIABLES_BASE.copy()


def _comprovar_taula(df: pd.DataFrame, columnes: list[str], claus: list[str], nom: str) -> None:
    falten = set(columnes) - set(df.columns)
    if falten:
        raise ValueError(f"{nom}: falten columnes {sorted(falten)}")
    if df[claus].isna().any().any():
        raise ValueError(f"{nom}: hi ha claus absents")
    if df.duplicated(claus).any():
        raise ValueError(f"{nom}: hi ha claus duplicades {claus}")


def construir_features(
    lectures: pd.DataFrame,
    buildings: pd.DataFrame,
    meteo: pd.DataFrame,
    pais_per_defecte: str = "US",
) -> pd.DataFrame:
    """Uneix consum, metadades normalitzades, meteorologia i calendari.

    Conserva una fila per lectura, ordenada per edifici i hora. No imputa
    meteorologia absent. Les dates han de compartir la referència horària local.
    La temperatura de 24 h inclou l'hora actual; s'usen dades observades.
    El retard setmanal només serveix de referència per a la línia base.
    """
    lectures = lectures.copy()
    meteo = meteo.copy()
    _comprovar_taula(lectures, ["building_id", "timestamp", "consum_kwh"], ["building_id", "timestamp"], "Lectures")
    if lectures.empty:
        raise ValueError("No hi ha lectures per construir les variables")
    meta_cols = ["building_id", "site_id", "pais", "superficie_m2", "us_principal"]
    _comprovar_taula(buildings, meta_cols, ["building_id"], "Metadades")
    meteo_cols = ["site_id", "timestamp", "temperatura", "humitat", "radiacio", "precipitacio"]
    _comprovar_taula(meteo, meteo_cols, ["site_id", "timestamp"], "Meteorologia")
    for taula, nom in [(lectures, "Lectures"), (meteo, "Meteorologia")]:
        taula["timestamp"] = pd.to_datetime(taula["timestamp"], errors="raise")
        _comprovar_taula(taula, [], ["building_id", "timestamp"] if nom == "Lectures" else ["site_id", "timestamp"], nom)
    coincidencies = set(lectures.columns) & (set(meta_cols) - {"building_id"})
    if coincidencies:
        raise ValueError(f"Les lectures ja contenen metadades: {sorted(coincidencies)}")
    df = lectures.merge(buildings[meta_cols], on="building_id", how="left", validate="many_to_one")
    if df["site_id"].isna().any():
        raise ValueError("Hi ha lectures sense metadades de lloc")
    pais_absent = df["pais"].isna() | df["pais"].astype("string").str.strip().eq("")
    if pais_absent.any():
        log.warning("País absent en %d files: s'aplica %s", int(pais_absent.sum()), pais_per_defecte)
        df.loc[pais_absent, "pais"] = pais_per_defecte
    # La font meteorològica es conserva per facilitar la traçabilitat.
    cols = meteo_cols + (["font"] if "font" in meteo else [])
    if set(df.columns) & (set(cols) - {"site_id", "timestamp"}):
        raise ValueError("Les lectures ja contenen columnes meteorològiques")
    df = df.merge(meteo[cols], on=["site_id", "timestamp"], how="left", validate="many_to_one")
    df = df.sort_values(["building_id", "timestamp"]).reset_index(drop=True)
    cal = variables_calendari(df["timestamp"], df["pais"])
    df = pd.concat([df, cal], axis=1)
    df["cdh"] = np.clip(df["temperatura"] - BASE_REFRIGERACIO, 0, None)
    df["hdh"] = np.clip(BASE_CALEFACCIO - df["temperatura"], 0, None)
    df["temp_mitjana_24h"] = (
        df.groupby("building_id", sort=False)
        .rolling("24h", on="timestamp", min_periods=1)["temperatura"].mean().to_numpy()
    )
    # Una setmana exacta, no 168 files: també funciona si falten hores.
    anterior = df[["building_id", "timestamp", "consum_kwh"]].copy()
    anterior["timestamp"] += pd.Timedelta(weeks=1)
    anterior = anterior.rename(columns={"consum_kwh": "consum_setmana_anterior"})
    df = df.merge(anterior, on=["building_id", "timestamp"], how="left", validate="one_to_one")
    log.info("Features: %d files, %d variables base", len(df), len(VARIABLES_BASE))
    return df
