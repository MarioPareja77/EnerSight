"""
EnerSight · M4 — Models candidats
=================================
Responsable: Ian Flores Fernández (tasca 3.3.1 · requisit RF05)

Totes les famílies tenen la mateixa interfície (ajustar / predir) perquè el
codi d'entrenament les pugui comparar en igualtat de condicions:

    baseline       línia base estacional: consum de la mateixa hora de la setmana anterior
    ridge          regressió lineal regularitzada (L2) amb variables estandarditzades
"""

from __future__ import annotations

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

try:
    from ..variables.features import VARIABLES_MODEL
except ImportError:  # variables/features.py (M3) encara no és a main: llista provisional
    VARIABLES_MODEL = [
        "hora", "dia_setmana", "cap_setmana", "festiu", "laborable", "mes",
        "hora_sin", "hora_cos", "dow_sin", "dow_cos", "doy_sin", "doy_cos",
        "temperatura", "humitat", "radiacio", "precipitacio",
        "cdh", "hdh", "temp_mitjana_24h",
    ]


class ModelBase:
    nom = "base"

    def ajustar(self, df: pd.DataFrame) -> "ModelBase":
        raise NotImplementedError

    def predir(self, df: pd.DataFrame) -> np.ndarray:
        raise NotImplementedError


class LiniaBase(ModelBase):
    """Mateixa hora de la setmana anterior; si no hi és, mitjana per (dia, hora) de l'entrenament."""

    nom = "baseline"

    def ajustar(self, df):
        self.perfil_ = df.groupby(["dia_setmana", "hora"])["consum_kwh"].mean()
        return self

    def predir(self, df):
        reserva = self.perfil_.reindex(pd.MultiIndex.from_arrays([df["dia_setmana"], df["hora"]])).to_numpy()
        return np.where(df["consum_setmana_anterior"].notna(), df["consum_setmana_anterior"], reserva)


class ModelSklearn(ModelBase):
    """Embolcall genèric per a qualsevol regressor de scikit-learn."""

    def __init__(self, nom: str, estimador):
        self.nom = nom
        self.estimador = estimador

    def ajustar(self, df):
        self.estimador.fit(df[VARIABLES_MODEL], df["consum_kwh"])
        return self

    def predir(self, df):
        return np.clip(self.estimador.predict(df[VARIABLES_MODEL]), 0, None)


def crear_model(nom: str, cfg_models: dict, llavor: int, max_depth: int | None = None) -> ModelBase | None:
    """Fàbrica de models. Retorna None si la família no està disponible a l'entorn."""
    if nom == "baseline":
        return LiniaBase()
    if nom == "ridge":
        return ModelSklearn("ridge", make_pipeline(StandardScaler(), Ridge(alpha=1.0)))
    raise ValueError(f"Model desconegut: {nom}")
