"""
EnerSight · M4 — Seguiment de la deriva del model (MAPE mòbil)
==============================================================
Responsable: Ian Flores Fernández (TEA4 · apartat 3.8 de la memòria)

Un model entrenat amb dades antigues es va degradant quan l'edifici canvia d'ús,
d'horari o d'equipament. Per detectar-ho, es calcula el MAPE de cada dia i se'n
fa la mitjana mòbil dels últims N dies (per defecte, 30).

Es mostra un avís de reentrenament quan el MAPE mòbil supera el llindar:

    llindar = max(llindar_absolut_pct, factor_relatiu · MAPE de referència)

on el MAPE de referència és el del conjunt de validació (com funcionava el model
quan es va triar). Així no s'avisa d'edificis que sempre han tingut un error alt
però estable i sí dels que empitjoren.

Funcions sense Streamlit: les fa servir el tauler (Ainoa) i l'API REST.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

PER_DEFECTE = {"finestra_dies": 30, "llindar_absolut_pct": 20.0, "factor_relatiu": 1.5, "min_dies": 7}


def _mape_dia(grup: pd.DataFrame) -> float:
    real, pred = grup["real"].to_numpy(float), grup["prediccio"].to_numpy(float)
    mascara = np.abs(real) > 1e-9
    if not mascara.any():
        return np.nan
    return float(100 * np.mean(np.abs((real[mascara] - pred[mascara]) / real[mascara])))


def mape_diari(prediccions: pd.DataFrame) -> pd.DataFrame:
    """MAPE de cada edifici i dia (columnes: building_id, dia, mape)."""
    if prediccions.empty:
        return pd.DataFrame(columns=["building_id", "dia", "mape"])
    df = prediccions.assign(dia=pd.to_datetime(prediccions["timestamp"]).dt.normalize())
    files = [
        {"building_id": e, "dia": d, "mape": _mape_dia(g)}
        for (e, d), g in df.groupby(["building_id", "dia"], sort=True)
    ]
    return pd.DataFrame(files)


def mape_mobil(prediccions: pd.DataFrame, finestra_dies: int = 30, min_dies: int = 7) -> pd.DataFrame:
    """MAPE mòbil per edifici: mitjana dels MAPE diaris dels últims `finestra_dies` dies.

    Els primers dies (menys de `min_dies` de dades) queden buits per no avisar
    amb massa poca informació.
    """
    diari = mape_diari(prediccions)
    if diari.empty:
        return diari.assign(mape_mobil=pd.Series(dtype=float))
    diari = diari.sort_values(["building_id", "dia"])
    diari["mape_mobil"] = (
        diari.groupby("building_id")["mape"]
        .transform(lambda s: s.rolling(finestra_dies, min_periods=min_dies).mean())
    )
    return diari.reset_index(drop=True)


def llindar_reentrenament(mape_referencia: float, cfg: dict | None = None) -> float:
    c = {**PER_DEFECTE, **(cfg or {})}
    ref = 0.0 if mape_referencia is None or np.isnan(mape_referencia) else float(mape_referencia)
    return max(float(c["llindar_absolut_pct"]), float(c["factor_relatiu"]) * ref)


def estat_deriva(prediccions: pd.DataFrame, metriques: pd.DataFrame, model: str, cfg: dict | None = None) -> pd.DataFrame:
    """Estat de deriva de cada edifici per a un model.

    `prediccions`: taula del contracte (building_id, timestamp, model, conjunt, real, prediccio...).
    `metriques`:   metriques_per_edifici.csv (per obtenir el MAPE de validació de referència).

    Retorna una fila per edifici: building_id, mape_referencia, mape_mobil_actual,
    llindar, cal_reentrenar, dia.
    """
    c = {**PER_DEFECTE, **(cfg or {})}
    pred = prediccions[(prediccions["model"] == model) & (prediccions["conjunt"] == "prova")]
    mobil = mape_mobil(pred, c["finestra_dies"], c["min_dies"]).dropna(subset=["mape_mobil"])
    if mobil.empty:
        return pd.DataFrame(columns=["building_id", "dia", "mape_referencia", "mape_mobil_actual", "llindar", "cal_reentrenar"])
    ultim = mobil.sort_values("dia").groupby("building_id").tail(1)
    ref = (metriques[(metriques["model"] == model) & (metriques["conjunt"] == "validacio")]
           .set_index("building_id")["mape"])
    out = pd.DataFrame({
        "building_id": ultim["building_id"].to_numpy(),
        "dia": ultim["dia"].to_numpy(),
        "mape_referencia": ultim["building_id"].map(ref).to_numpy(dtype=float),
        "mape_mobil_actual": ultim["mape_mobil"].to_numpy(dtype=float),
    })
    out["llindar"] = [llindar_reentrenament(r, c) for r in out["mape_referencia"]]
    out["cal_reentrenar"] = out["mape_mobil_actual"] > out["llindar"]
    return out.sort_values(["cal_reentrenar", "mape_mobil_actual"], ascending=[False, False]).reset_index(drop=True)
