"""
EnerSight · M5 — Lògica de detecció de desviacions i alertes
============================================================
Responsable: Ainoa Piudo Cabello (tasca 3.4.2 · requisits RF08, RF09 i RF11)

Residu:     r = consum real − predicció
σ:          desviació típica dels residus de VALIDACIÓ, per edifici i tipus de dia
            (laborable / no laborable), tal com estableix l'apartat 3.7 de la memòria.

Criteris (Taula 16 de la memòria, configurables des del tauler):

    Atenció   |r| > k_atencio·σ  durant ≥ durada_atencio hores consecutives
    Crítica   |r| > k_critica·σ  durant ≥ durada_critica hores consecutives

Un episodi d'alerta és una tirada d'hores consecutives amb |r| > k_atencio·σ i
el mateix signe del residu (excés o defecte de consum). Si dins de l'episodi hi
ha una subtirada que compleix el criteri crític, tot l'episodi és 'critica'.
"""

from __future__ import annotations

import numpy as np
import pandas as pd

# Valor mínim de σ: evita dividir per zero si un edifici té residus constants.
SIGMA_MINIMA = 1e-6


def estimar_sigma(prediccions_validacio: pd.DataFrame) -> pd.DataFrame:
    """σ dels residus de validació per (edifici, laborable)."""
    # Agrupem per edifici i tipus de dia, i calculem la desviació típica del residu.
    sigma = (prediccions_validacio.groupby(["building_id", "laborable"])["residu"]
             .std().clip(lower=SIGMA_MINIMA).rename("sigma").reset_index())
    return sigma


def _tirades(mascara: np.ndarray) -> list[tuple[int, int]]:
    """Retorna les tirades de True com a parelles (inici, fi_exclusiu)."""
    if not mascara.any():
        return []
    # Posem un 0 al principi i al final i mirem on canvia el valor:
    # +1 = comença una tirada de True, -1 = s'acaba (posició exclusiva).
    canvis = np.diff(np.concatenate(([0], mascara.astype(int), [0])))
    return list(zip(np.flatnonzero(canvis == 1), np.flatnonzero(canvis == -1)))


def _te_tirada(mascara: np.ndarray, durada: int) -> bool:
    """Diu si hi ha alguna tirada de True amb almenys 'durada' hores."""
    return any(fi - ini >= durada for ini, fi in _tirades(mascara))


def detectar_alertes_edifici(df: pd.DataFrame, k_atencio: float, durada_atencio: int,
                             k_critica: float, durada_critica: int) -> list[dict]:
    """Detecta episodis d'alerta en la sèrie (ordenada) d'un sol edifici."""
    df = df.sort_values("timestamp").reset_index(drop=True)
    # Les hores no consecutives (buits) tallen els episodis.
    # 'salt' és un número que augmenta cada cop que hi ha un buit de dades.
    salt = df["timestamp"].diff().ne(pd.Timedelta("1h")).cumsum().to_numpy()
    # z = residu mesurat en unitats de σ (quantes σ s'allunya de la predicció).
    z = (df["residu"] / df["sigma"]).to_numpy()
    alertes = []
    # Repetim per als excessos (signe +1) i per als defectes (signe -1).
    for signe, nom_signe in ((1, "exces"), (-1, "defecte")):
        fora = (signe * z) > k_atencio          # hores que superen el llindar d'atenció
        for ini, fi in _tirades(fora):
            # Si l'episodi creua un buit, el partim pels trams continus.
            for tram in np.unique(salt[ini:fi]):
                idx = np.arange(ini, fi)[salt[ini:fi] == tram]
                # Massa curt: no arriba a la durada mínima, no és alerta.
                if len(idx) < durada_atencio:
                    continue
                # Si dins hi ha una tirada prou llarga per sobre del llindar crític, és crítica.
                critica = _te_tirada((signe * z[idx]) > k_critica, durada_critica)
                alertes.append({
                    "building_id": df.loc[idx[0], "building_id"],
                    "inici": df.loc[idx[0], "timestamp"],
                    "fi": df.loc[idx[-1], "timestamp"],
                    "hores": int(len(idx)),
                    "gravetat": "critica" if critica else "atencio",
                    "signe": nom_signe,
                    "desviacio_max_sigma": float(np.max(np.abs(z[idx]))),   # pic de l'episodi
                    "exces_kwh": float(df.loc[idx, "residu"].sum()),        # energia total desviada
                })
    return alertes


def detectar_alertes(prediccions: pd.DataFrame, sigma: pd.DataFrame, k_atencio: float = 3.0,
                     durada_atencio: int = 3, k_critica: float = 4.0, durada_critica: int = 6) -> pd.DataFrame:
    """Aplica la detecció a tots els edificis d'una taula de prediccions."""
    # Afegim a cada fila la σ que li correspon (edifici + tipus de dia).
    df = prediccions.merge(sigma, on=["building_id", "laborable"], how="left")
    # Si falta σ per a algun tipus de dia, fem servir la mediana de l'edifici.
    df["sigma"] = df["sigma"].fillna(df.groupby("building_id")["sigma"].transform("median"))
    totes = []
    for _, grup in df.groupby("building_id"):
        totes += detectar_alertes_edifici(grup, k_atencio, durada_atencio, k_critica, durada_critica)
    columnes = ["building_id", "inici", "fi", "hores", "gravetat", "signe", "desviacio_max_sigma", "exces_kwh"]
    alertes = pd.DataFrame(totes, columns=columnes)
    return alertes.sort_values(["inici", "building_id"]).reset_index(drop=True)


def afegir_z(prediccions: pd.DataFrame, sigma: pd.DataFrame) -> pd.DataFrame:
    """Afegeix les columnes sigma i z (residu en unitats de σ), útils per al tauler."""
    df = prediccions.merge(sigma, on=["building_id", "laborable"], how="left")
    df["z"] = df["residu"] / df["sigma"]
    return df