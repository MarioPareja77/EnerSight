"""
EnerSight · M4 — Models candidats
=================================
Responsable: Ian Flores Fernández (tasca 3.3.2 · requisit RF05)

Totes les famílies tenen la mateixa interfície (ajustar / predir) perquè el
codi d'entrenament les pugui comparar en igualtat de condicions:

    baseline       línia base estacional: consum de la mateixa hora de la setmana anterior
    ridge          regressió lineal regularitzada (L2) amb variables estandarditzades
    random_forest  bosc aleatori (scikit-learn)
    xgboost        gradient boosting (XGBoost; si no està instal·lat, HistGradientBoosting)
    prophet        sèries temporals amb estacionalitats i regressors meteorològics
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd
from sklearn.ensemble import HistGradientBoostingRegressor, RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from ..variables.features import VARIABLES_MODEL

log = logging.getLogger(__name__)

try:
    from xgboost import XGBRegressor
except ImportError:  # pragma: no cover
    XGBRegressor = None

try:
    from prophet import Prophet
    logging.getLogger("cmdstanpy").setLevel(logging.WARNING)
except ImportError:  # pragma: no cover
    Prophet = None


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


class ModelProphet(ModelBase):
    nom = "prophet"
    REGRESSORS = ["temperatura", "humitat", "radiacio", "laborable"]

    def ajustar(self, df):
        self.model_ = Prophet(daily_seasonality=True, weekly_seasonality=True, yearly_seasonality=True)
        for r in self.REGRESSORS:
            self.model_.add_regressor(r)
        entrada = df.rename(columns={"timestamp": "ds", "consum_kwh": "y"})[["ds", "y", *self.REGRESSORS]]
        self.model_.fit(entrada)
        return self

    def predir(self, df):
        entrada = df.rename(columns={"timestamp": "ds"})[["ds", *self.REGRESSORS]]
        return np.clip(self.model_.predict(entrada)["yhat"].to_numpy(), 0, None)


def crear_model(nom: str, cfg_models: dict, llavor: int, max_depth: int | None = None) -> ModelBase | None:
    """Fàbrica de models. Retorna None si la família no està disponible a l'entorn."""
    if nom == "baseline":
        return LiniaBase()
    if nom == "ridge":
        return ModelSklearn("ridge", make_pipeline(StandardScaler(), Ridge(alpha=1.0)))
    if nom == "random_forest":
        p = cfg_models.get("random_forest", {})
        return ModelSklearn("random_forest", RandomForestRegressor(
            n_estimators=p.get("n_estimators", 200),
            max_depth=max_depth or p.get("max_depth_opcions", [None])[0],
            min_samples_leaf=3, n_jobs=1, random_state=llavor))
    if nom == "xgboost":
        p = cfg_models.get("xgboost", {})
        if XGBRegressor is not None:
            return ModelSklearn("xgboost", XGBRegressor(
                n_estimators=p.get("n_estimators", 400), learning_rate=p.get("learning_rate", 0.05),
                max_depth=p.get("max_depth", 6), subsample=0.8, colsample_bytree=0.8,
                random_state=llavor, n_jobs=1))
        log.debug("XGBoost no instal·lat: s'usa HistGradientBoostingRegressor amb el mateix paper")
        return ModelSklearn("xgboost", HistGradientBoostingRegressor(
            max_iter=p.get("n_estimators", 400), learning_rate=p.get("learning_rate", 0.05),
            max_depth=p.get("max_depth", 6), random_state=llavor))
    if nom == "prophet":
        return ModelProphet() if Prophet is not None else None
    raise ValueError(f"Model desconegut: {nom}")
