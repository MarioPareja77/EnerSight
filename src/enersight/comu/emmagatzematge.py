"""
EnerSight · M2 — Emmagatzematge (Parquet + SQLite)
==================================================
Responsable: Mario Pareja Nieto (tasques 2.1 i 3.1.3)

Implementa el model de dades de la memòria tècnica (Taula 15):

    readings, weather, features, predictions  -> fitxers Parquet (gran volum)
    buildings, alerts, map_ids               -> base de dades SQLite (relacional)

Les etapes del pipeline només es comuniquen a través d'aquests fitxers, de manera
que qualsevol etapa es pot substituir per una versió distribuïda (Spark/Dask)
sense tocar les altres (apartat 3.2.1 de la memòria).

Si l'entorn no té cap motor Parquet (pyarrow), es fa servir CSV comprimit com a
alternativa perquè el prototip continuï funcionant, i es deixa constància al log.
"""

from __future__ import annotations

import logging
import sqlite3
from contextlib import closing
from pathlib import Path

import pandas as pd

log = logging.getLogger(__name__)

try:  # comprovem una sola vegada si hi ha motor Parquet
    import pyarrow  # noqa: F401
    TE_PARQUET = True
except ImportError:  # pragma: no cover - depèn de l'entorn
    TE_PARQUET = False


# --------------------------------------------------------------------------
# Taules de gran volum (Parquet)
# --------------------------------------------------------------------------
def _ruta_real(ruta: Path) -> Path:
    return ruta if TE_PARQUET else ruta.with_suffix(".csv.gz")


def escriure_taula(df: pd.DataFrame, ruta: Path) -> Path:
    """Desa un DataFrame en Parquet (o CSV.gz si no hi ha pyarrow)."""
    ruta = _ruta_real(Path(ruta))
    ruta.parent.mkdir(parents=True, exist_ok=True)
    if TE_PARQUET:
        df.to_parquet(ruta, index=False)
    else:
        log.warning("pyarrow no disponible: es desa %s en CSV comprimit", ruta.name)
        df.to_csv(ruta, index=False, compression="gzip")
    log.info("Desada la taula %s (%d files)", ruta.name, len(df))
    return ruta


def llegir_taula(ruta: Path, columnes_data: tuple[str, ...] = ("timestamp",)) -> pd.DataFrame:
    """Llegeix una taula desada amb `escriure_taula`."""
    ruta = _ruta_real(Path(ruta))
    if not ruta.exists():
        raise FileNotFoundError(f"No existeix {ruta}. Heu executat l'etapa anterior del pipeline?")
    if TE_PARQUET:
        return pd.read_parquet(ruta)
    df = pd.read_csv(ruta)
    for col in columnes_data:
        if col in df.columns:
            df[col] = pd.to_datetime(df[col])
    return df


def existeix_taula(ruta: Path) -> bool:
    return _ruta_real(Path(ruta)).exists()


# --------------------------------------------------------------------------
# Taules relacionals (SQLite)
# --------------------------------------------------------------------------
ESQUEMA_SQL = """
CREATE TABLE IF NOT EXISTS buildings (
    building_id      TEXT PRIMARY KEY,   -- identificador codificat (ED-001...)
    site_id          TEXT NOT NULL,
    us_principal     TEXT,
    superficie_m2    REAL,
    any_construccio  REAL,
    lat              REAL,
    lng              REAL,
    timezone         TEXT,
    pais             TEXT,
    completitud      REAL
);
CREATE TABLE IF NOT EXISTS map_ids (            -- taula de pseudonimització (RNF05)
    building_id      TEXT PRIMARY KEY,
    id_original      TEXT NOT NULL UNIQUE
);
CREATE TABLE IF NOT EXISTS alerts (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    building_id      TEXT NOT NULL,
    inici            TEXT NOT NULL,
    fi               TEXT NOT NULL,
    hores            INTEGER NOT NULL,
    gravetat         TEXT NOT NULL CHECK (gravetat IN ('atencio', 'critica')),
    signe            TEXT NOT NULL CHECK (signe IN ('exces', 'defecte')),
    desviacio_max_sigma REAL,
    exces_kwh        REAL,
    model            TEXT,
    estat            TEXT NOT NULL DEFAULT 'oberta',
    creada           TEXT DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_alerts_edifici ON alerts (building_id, inici);
"""


def connectar(ruta_db: Path) -> sqlite3.Connection:
    ruta_db.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta_db)
    con.executescript(ESQUEMA_SQL)
    return con


def desar_sql(df: pd.DataFrame, taula: str, ruta_db: Path, substituir: bool = True) -> None:
    """Desa un DataFrame en una taula SQLite respectant l'esquema definit."""
    with closing(connectar(ruta_db)) as con:
        if substituir:
            con.execute(f"DELETE FROM {taula}")
        df.to_sql(taula, con, if_exists="append", index=False)
        con.commit()
    log.info("SQLite: %d files a la taula '%s'", len(df), taula)


def llegir_sql(consulta: str, ruta_db: Path, params: tuple = ()) -> pd.DataFrame:
    """Lectura en mode només lectura: el tauler munta el volum de dades com a 'ro'."""
    if not Path(ruta_db).exists():
        raise FileNotFoundError(f"No existeix la base de dades {ruta_db}")
    with closing(sqlite3.connect(f"file:{Path(ruta_db).resolve()}?mode=ro", uri=True)) as con:
        return pd.read_sql_query(consulta, con, params=params)
