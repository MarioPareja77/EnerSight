"""
EnerSight · M4 — Entrenament i comparació de models
===================================================
Responsable: Ian Flores Fernández (tasca 3.3.2 · requisits RF05–RF07)

Per a cada edifici (en paral·lel amb joblib: el problema és "embarrassingly
parallel", apartat 3.2.1 de la memòria) i per a cada model candidat:

  a) ajust amb 'entrenament_curt' i predicció de la 'validacio'
     -> mètriques de validació i residus per a la σ de les alertes;
  b) reajust amb tot l''entrenament' i predicció de la 'prova'
     -> mètriques de prova (les que es reporten).
"""

from __future__ import annotations

import logging
from pathlib import Path

import joblib
import pandas as pd
from joblib import Parallel, delayed

from ..variables.features import VARIABLES_MODEL
from .candidats import crear_model
from .metriques import calcular_metriques
from .preparacio import files_valides, particio_temporal

log = logging.getLogger(__name__)


def entrenar_edifici(edifici: str, df: pd.DataFrame, cfg_models: dict, llavor: int,
                     amb_prophet: bool, dir_models: Path) -> tuple[list[dict], list[pd.DataFrame]]:
    """Entrena i avalua tots els candidats per a un edifici."""
    p = particio_temporal(df, cfg_models["inici_prova"], cfg_models["setmanes_validacio"])
    tr_curt, val = files_valides(p.entrenament_curt, VARIABLES_MODEL), files_valides(p.validacio, VARIABLES_MODEL)
    tr, prova = files_valides(p.entrenament, VARIABLES_MODEL), files_valides(p.prova, VARIABLES_MODEL)

    metriques, prediccions = [], []
    for nom in cfg_models["candidats"]:
        if nom == "prophet" and not amb_prophet:
            continue
        model = crear_model(nom, cfg_models, llavor)
        if model is None:
            continue
        for conjunt, d_ajust, d_pred in (("validacio", tr_curt, val), ("prova", tr, prova)):
            model.ajustar(d_ajust)
            yhat = model.predir(d_pred)
            m = calcular_metriques(d_pred["consum_kwh"], yhat)
            metriques.append({"building_id": edifici, "model": nom, "conjunt": conjunt, "n": len(d_pred), **m})
            prediccions.append(pd.DataFrame({
                "building_id": edifici, "timestamp": d_pred["timestamp"].to_numpy(), "model": nom,
                "conjunt": conjunt, "prediccio": yhat, "real": d_pred["consum_kwh"].to_numpy(),
                "laborable": d_pred["laborable"].to_numpy(),
            }))
        # Es desa el model ajustat amb tot l'entrenament (el que s'usarà en producció / API).
        joblib.dump(model, dir_models / f"{edifici}_{nom}.joblib")
    return metriques, prediccions


def entrenar_tots(features: pd.DataFrame, cfg_models: dict, llavor: int, dir_models: Path):
    """Executa l'entrenament per a tots els edificis. Retorna (metriques, prediccions)."""
    dir_models.mkdir(parents=True, exist_ok=True)
    edificis = sorted(features["building_id"].unique())
    amb_prophet = set(edificis[: cfg_models.get("prophet_max_edificis", 10)])
    resultats = Parallel(n_jobs=cfg_models.get("n_jobs", -1))(
        delayed(entrenar_edifici)(e, features[features["building_id"] == e], cfg_models, llavor, e in amb_prophet, dir_models)
        for e in edificis
    )
    metriques = pd.DataFrame([m for r in resultats for m in r[0]])
    prediccions = pd.concat([p for r in resultats for p in r[1]], ignore_index=True)
    prediccions["residu"] = prediccions["real"] - prediccions["prediccio"]
    log.info("Entrenats %d edificis · %d combinacions edifici-model", len(edificis),
             metriques[["building_id", "model"]].drop_duplicates().shape[0])
    return metriques, prediccions
