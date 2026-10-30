"""
EnerSight · M4 — Mètriques d'error
==================================
Responsable: Ian Flores Fernández (tasca 3.3.3 · requisits RF06 i RNF01)

    RMSE, MAE, MAPE (excloent consums reals nuls), CV(RMSE) i NMBE.

Criteri d'acceptació de l'ASHRAE Guideline 14 per a dades horàries:
    CV(RMSE) ≤ 30 %   i   |NMBE| ≤ 10 %
"""

from __future__ import annotations

import numpy as np

LIMIT_CVRMSE = 30.0
LIMIT_NMBE = 10.0


def rmse(y, yhat) -> float:
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    return float(np.sqrt(np.mean((y - yhat) ** 2)))


def mae(y, yhat) -> float:
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    return float(np.mean(np.abs(y - yhat)))


def mape(y, yhat) -> float:
    """MAPE (%) sense les hores amb consum real 0, on no està definit."""
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    mascara = np.abs(y) > 1e-9
    if not mascara.any():
        return float("nan")
    return float(100 * np.mean(np.abs((y[mascara] - yhat[mascara]) / y[mascara])))


def cv_rmse(y, yhat) -> float:
    """CV(RMSE) (%) = RMSE / mitjana(y) · 100."""
    mitjana = float(np.mean(y))
    return float("nan") if mitjana == 0 else 100 * rmse(y, yhat) / mitjana


def nmbe(y, yhat, p: int = 1) -> float:
    """NMBE (%) = Σ(y − ŷ) / ((n − p) · ȳ) · 100 (ASHRAE G14). Positiu = el model infraestima."""
    y, yhat = np.asarray(y, float), np.asarray(yhat, float)
    n, mitjana = len(y), float(np.mean(y))
    if n <= p or mitjana == 0:
        return float("nan")
    return float(100 * np.sum(y - yhat) / ((n - p) * mitjana))


def calcular_metriques(y, yhat) -> dict[str, float]:
    return {
        "rmse": rmse(y, yhat),
        "mae": mae(y, yhat),
        "mape": mape(y, yhat),
        "cv_rmse": cv_rmse(y, yhat),
        "nmbe": nmbe(y, yhat),
    }


def compleix_ashrae(cv: float, nm: float) -> bool:
    return bool(cv <= LIMIT_CVRMSE and abs(nm) <= LIMIT_NMBE)
