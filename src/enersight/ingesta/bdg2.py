"""
EnerSight · M1 — Descàrrega, selecció de la mostra i càrrega inicial de BDG2
============================================================================
Responsable: Mario Pareja Nieto (tasca 3.1.1 · requisit RF01)

Flux:
    1. Descarregar (una sola vegada) els CSV de BDG2: electricitat netejada,
       metadades i meteorologia. Els fitxers estan a Git LFS, per això es fa
       servir el domini media.githubusercontent.com (vegeu la incidència INC-01).
    2. Seleccionar la mostra d'edificis segons el criteri del capítol 4 de la
       memòria: ús principal educatiu o d'oficines, comptador d'electricitat i
       ≥ 90 % de registres vàlids, repartits entre diversos llocs (climes).
    3. Passar la taula de format ample (una columna per edifici) a format llarg
       (building_id, timestamp, consum_kwh), que és el que fa servir la resta
       del pipeline.
"""

from __future__ import annotations

import logging
from pathlib import Path

import pandas as pd
import requests

log = logging.getLogger(__name__)

FITXERS = {
    "url_electricitat": "electricity_cleaned.csv",
    "url_metadades": "metadata.csv",
    "url_meteo": "weather.csv",
}


# --------------------------------------------------------------------------
# 1. Descàrrega
# --------------------------------------------------------------------------
def descarregar_bdg2(cfg_bdg2: dict, dir_brut: Path, forcar: bool = False) -> dict[str, Path]:
    """Descarrega els fitxers de BDG2 a `dir_brut` si encara no hi són."""
    dir_brut.mkdir(parents=True, exist_ok=True)
    rutes: dict[str, Path] = {}
    for clau, nom in FITXERS.items():
        desti = dir_brut / nom
        rutes[clau] = desti
        if desti.exists() and desti.stat().st_size > 1024 and not forcar:
            log.info("BDG2: %s ja és a la cache local (%.1f MB)", nom, desti.stat().st_size / 1e6)
            continue
        url = cfg_bdg2[clau]
        log.info("BDG2: descarregant %s ...", url)
        with requests.get(url, stream=True, timeout=120) as resp:
            resp.raise_for_status()
            tmp = desti.with_suffix(".part")
            with open(tmp, "wb") as f:
                for bloc in resp.iter_content(chunk_size=1 << 20):
                    f.write(bloc)
            tmp.replace(desti)
        # Control de qualitat: un fitxer LFS mal resolt és un "pointer" de pocs bytes.
        if desti.stat().st_size < 1024:
            raise RuntimeError(f"{nom} sembla un pointer de Git LFS; reviseu l'URL de descàrrega")
    return rutes


# --------------------------------------------------------------------------
# 2. Selecció de la mostra
# --------------------------------------------------------------------------
def candidats_per_metadades(metadades: pd.DataFrame, usos: list[str]) -> pd.DataFrame:
    """Edificis amb comptador d'electricitat i ús principal dins de `usos`."""
    filtre = metadades["primaryspaceusage"].isin(usos) & (metadades["electricity"] == "Yes")
    return metadades.loc[filtre].copy()


def calcular_completitud(ample: pd.DataFrame) -> pd.Series:
    """Fracció de registres vàlids (no nuls i > 0) per columna d'edifici."""
    valors = ample.drop(columns=["timestamp"], errors="ignore")
    return (valors.notna() & (valors > 0)).mean()


def seleccionar_mostra(
    completitud: pd.Series,
    metadades: pd.DataFrame,
    completitud_minima: float,
    max_edificis: int,
    max_per_lloc: int,
) -> list[str]:
    """Tria els edificis més complets, alternant llocs per diversificar el clima."""
    taula = (
        metadades.set_index("building_id")
        .loc[completitud.index, ["site_id"]]
        .assign(completitud=completitud)
        .query("completitud >= @completitud_minima")
        .sort_values("completitud", ascending=False)
    )
    # Repartiment "round robin" per llocs: el millor de cada lloc, després el segon...
    taula["ordre_lloc"] = taula.groupby("site_id").cumcount()
    taula = taula[taula["ordre_lloc"] < max_per_lloc].sort_values(["ordre_lloc", "completitud"], ascending=[True, False])
    seleccio = taula.head(max_edificis).index.tolist()
    log.info(
        "Mostra: %d edificis de %d llocs (completitud mínima %.0f %%)",
        len(seleccio), taula.loc[seleccio, "site_id"].nunique(), completitud_minima * 100,
    )
    return seleccio


# --------------------------------------------------------------------------
# 3. Càrrega i pas a format llarg
# --------------------------------------------------------------------------
def llegir_electricitat_ample(ruta: Path, columnes: list[str] | None = None) -> pd.DataFrame:
    """Llegeix el CSV ample de BDG2 (només les columnes demanades per estalviar memòria)."""
    usecols = None if columnes is None else ["timestamp", *columnes]
    df = pd.read_csv(ruta, usecols=usecols, parse_dates=["timestamp"])
    return df


def ample_a_llarg(ample: pd.DataFrame) -> pd.DataFrame:
    """(timestamp, edifici1, edifici2, ...) -> (building_id, timestamp, consum_kwh)."""
    llarg = ample.melt(id_vars="timestamp", var_name="building_id", value_name="consum_kwh")
    return llarg.sort_values(["building_id", "timestamp"]).reset_index(drop=True)


def carregar_mostra_bdg2(rutes: dict[str, Path], cfg_mostra: dict) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """Executa la tasca 3.1.1 completa i retorna (lectures, metadades, meteo_bdg2)."""
    metadades = pd.read_csv(rutes["url_metadades"])
    candidats = candidats_per_metadades(metadades, cfg_mostra["usos_principals"])

    capcalera = pd.read_csv(rutes["url_electricitat"], nrows=0).columns
    columnes = [c for c in candidats["building_id"] if c in capcalera]
    log.info("Candidats per metadades: %d edificis amb dades d'electricitat", len(columnes))

    ample = llegir_electricitat_ample(rutes["url_electricitat"], columnes)
    completitud = calcular_completitud(ample)
    seleccio = seleccionar_mostra(
        completitud,
        metadades,
        cfg_mostra["completitud_minima"],
        cfg_mostra["max_edificis"],
        cfg_mostra.get("max_edificis_per_lloc", 99),
    )

    lectures = ample_a_llarg(ample[["timestamp", *seleccio]])
    meta_sel = metadades[metadades["building_id"].isin(seleccio)].copy()
    meta_sel["completitud"] = meta_sel["building_id"].map(completitud)

    meteo = pd.read_csv(rutes["url_meteo"], parse_dates=["timestamp"])
    meteo = meteo[meteo["site_id"].isin(meta_sel["site_id"].unique())]
    return lectures, meta_sel, meteo
