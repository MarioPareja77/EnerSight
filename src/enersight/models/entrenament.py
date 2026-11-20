"""
EnerSight · M4 — Entrenament, comparació i selecció de models
=============================================================
Responsable: Ian Flores Fernández (tasques 3.3.2 i 3.3.3 · requisits RF05–RF07)

Per a cada edifici (en paral·lel amb joblib: el problema és "embarrassingly
parallel", apartat 3.2.1 de la memòria):

  1. Tria de hiperparàmetres del Random Forest amb validació d'origen mòbil.
  2. Per a cada model candidat:
       a) ajust amb 'entrenament_curt' i predicció de la 'validacio'
          -> mètriques de validació i residus per a la σ de les alertes;
       b) reajust amb tot l''entrenament' i predicció de la 'prova'
          -> mètriques de prova (les que es reporten).
  3. Selecció del model global: el de menor mediana de CV(RMSE) de VALIDACIÓ
     entre edificis (la prova no s'usa mai per decidir); en cas d'empat,
     el de menor dispersió (rang interquartílic). La línia base no és candidata.
"""

from __future__ import annotations

import json
import logging
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from joblib import Parallel, delayed

from ..variables.features import VARIABLES_MODEL
from .candidats import crear_model
from .metriques import calcular_metriques, compleix_ashrae
from .preparacio import files_valides, particio_temporal, plecs_origen_mobil

log = logging.getLogger(__name__)


def triar_max_depth(entrenament: pd.DataFrame, cfg_models: dict, llavor: int) -> int:
    """Origen mòbil: retorna la profunditat amb menor CV(RMSE) mitjà als plecs."""
    opcions = cfg_models.get("random_forest", {}).get("max_depth_opcions", [12])
    if len(opcions) == 1:
        return opcions[0]
    cfg_rapid = {"random_forest": {"n_estimators": 60}}  # versió lleugera només per triar
    errors = {}
    for profunditat in opcions:
        cvs = []
        for tr, va in plecs_origen_mobil(entrenament, cfg_models.get("plecs_origen_mobil", 3)):
            m = crear_model("random_forest", cfg_rapid, llavor, max_depth=profunditat).ajustar(tr)
            cvs.append(calcular_metriques(va["consum_kwh"], m.predir(va))["cv_rmse"])
        errors[profunditat] = np.mean(cvs) if cvs else np.inf
    return min(errors, key=errors.get)


def entrenar_edifici(edifici: str, df: pd.DataFrame, cfg_models: dict, llavor: int,
                     amb_prophet: bool, dir_models: Path) -> tuple[list[dict], list[pd.DataFrame]]:
    """Entrena i avalua tots els candidats per a un edifici."""
    p = particio_temporal(df, cfg_models["inici_prova"], cfg_models["setmanes_validacio"])
    tr_curt, val = files_valides(p.entrenament_curt, VARIABLES_MODEL), files_valides(p.validacio, VARIABLES_MODEL)
    tr, prova = files_valides(p.entrenament, VARIABLES_MODEL), files_valides(p.prova, VARIABLES_MODEL)
    max_depth = triar_max_depth(tr_curt, cfg_models, llavor)

    metriques, prediccions = [], []
    for nom in cfg_models["candidats"]:
        if nom == "prophet" and not amb_prophet:
            continue
        model = crear_model(nom, cfg_models, llavor, max_depth=max_depth)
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


def seleccionar_model(metriques: pd.DataFrame) -> tuple[str, pd.DataFrame]:
    """Model global amb menor mediana de CV(RMSE) de validació (desempat: IQR)."""
    val = metriques[metriques["conjunt"] == "validacio"]
    n_edificis = val["building_id"].nunique()
    resum = val.groupby("model")["cv_rmse"].agg(
        mediana="median", iqr=lambda s: s.quantile(0.75) - s.quantile(0.25), edificis="count")
    # Només competeixen els models avaluats a tots els edificis (Prophet s'avalua en un subconjunt).
    # La línia base és la REFERÈNCIA a superar, però no és candidata: repeteix el consum de la
    # setmana anterior i, per tant, una anomalia genera una falsa alerta "eco" una setmana
    # després (decisió de la reunió del 15/11/2026, canvi CC-05).
    elegibles = resum[(resum["edificis"] == n_edificis) & (resum.index != "baseline")].sort_values(["mediana", "iqr"])
    return elegibles.index[0], resum.sort_values("mediana")


def resum_prova(metriques: pd.DataFrame) -> pd.DataFrame:
    """Resum per model del conjunt de prova, amb el % d'edificis que compleixen ASHRAE G14."""
    prova = metriques[metriques["conjunt"] == "prova"].copy()
    prova["compleix_ashrae"] = [compleix_ashrae(c, n) for c, n in zip(prova["cv_rmse"], prova["nmbe"])]
    return prova.groupby("model").agg(
        edificis=("building_id", "nunique"),
        cv_rmse_mediana=("cv_rmse", "median"),
        nmbe_mediana=("nmbe", "median"),
        mape_mediana=("mape", "median"),
        pct_compleix_ashrae=("compleix_ashrae", lambda s: 100 * s.mean()),
    ).round(2).sort_values("cv_rmse_mediana")


def entrenar_tots(features: pd.DataFrame, cfg_models: dict, llavor: int, dir_models: Path, dir_informes: Path):
    """Executa l'entrenament per a tots els edificis. Retorna (metriques, prediccions, model_seleccionat)."""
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

    seleccionat, resum_val = seleccionar_model(metriques)
    taula_prova = resum_prova(metriques)
    dir_informes.mkdir(parents=True, exist_ok=True)
    metriques.round(4).to_csv(dir_informes / "metriques_per_edifici.csv", index=False)
    resum_val.round(3).to_csv(dir_informes / "resum_validacio.csv")
    taula_prova.to_csv(dir_informes / "resum_prova.csv")
    pct = float(taula_prova.loc[seleccionat, "pct_compleix_ashrae"])
    (dir_informes / "seleccio_model.json").write_text(json.dumps({
        "model_seleccionat": seleccionat,
        "criteri": "mediana de CV(RMSE) de validació (desempat: IQR)",
        "pct_edificis_compleixen_ashrae_prova": pct,
        "objectiu_RNF01_assolit": pct >= 70,
    }, indent=2, ensure_ascii=False), encoding="utf-8")
    log.info("Model seleccionat: %s · %.1f %% d'edificis compleixen ASHRAE G14 a la prova", seleccionat, pct)
    log.info("Resum de la prova:\n%s", taula_prova.to_string())
    return metriques, prediccions, seleccionat
