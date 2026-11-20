"""
EnerSight · M5 — Predicció amb models desats
============================================
Responsable: Ian Flores Fernández (tasques 3.3.3 i 4.2)

Funcions per carregar el model desat d'un edifici i predir un període nou.
Les fa servir el tauler (Ainoa) i les farà servir l'API REST prevista al TEA4.

El contracte de dades amb el tauler (prova d'integració 4.2) és la taula
'predictions' amb les columnes:
    building_id, timestamp, model, conjunt, prediccio, real, residu, laborable
"""

from __future__ import annotations

from pathlib import Path

import joblib
import pandas as pd

COLUMNES_PREDICCIONS = ["building_id", "timestamp", "model", "conjunt", "prediccio", "real", "residu", "laborable"]


def carregar_model(dir_models: Path, edifici: str, model: str):
    ruta = Path(dir_models) / f"{edifici}_{model}.joblib"
    if not ruta.exists():
        raise FileNotFoundError(f"No hi ha cap model desat per a {edifici} ({model})")
    return joblib.load(ruta)


def predir_periode(dir_models: Path, edifici: str, model: str, features: pd.DataFrame) -> pd.DataFrame:
    """Prediu el consum d'un edifici per a les files de `features` (mateix esquema que M3)."""
    m = carregar_model(dir_models, edifici, model)
    df = features[features["building_id"] == edifici]
    out = df[["building_id", "timestamp", "consum_kwh", "laborable"]].rename(columns={"consum_kwh": "real"})
    out["prediccio"] = m.predir(df)
    out["residu"] = out["real"] - out["prediccio"]
    out["model"], out["conjunt"] = model, "nou"
    return out[COLUMNES_PREDICCIONS]


def validar_contracte(prediccions: pd.DataFrame) -> None:
    """Comprova que la taula de prediccions compleix el contracte amb el tauler."""
    falten = set(COLUMNES_PREDICCIONS) - set(prediccions.columns)
    if falten:
        raise ValueError(f"A la taula de prediccions hi falten columnes: {sorted(falten)}")
    if prediccions.duplicated(["building_id", "timestamp", "model", "conjunt"]).any():
        raise ValueError("Hi ha prediccions duplicades per (edifici, hora, model, conjunt)")
