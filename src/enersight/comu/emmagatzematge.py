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


