"""
EnerSight · M4 — Preparació de dades per a l'entrenament
========================================================
Responsable: Ian Flores Fernández (tasca 3.3.1)

Partició estrictament temporal (per evitar la fuga de dades, Taula 7):

    |---------------- entrenament ----------------|-- validació --|---- prova ----|
    2016-01-01                         (inici_prova − N setmanes)  2017-10-01   2017-12-31

* entrenament_curt = entrenament sense les últimes N setmanes -> s'usa per
  predir la validació, obtenir-ne els residus i estimar la σ de les alertes.
* entrenament (complet) -> s'usa per reentrenar i predir el període de prova.
* Origen mòbil: plecs successius dins de l'entrenament per triar hiperparàmetres.
"""

from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass
class Particio:
    entrenament: pd.DataFrame
    entrenament_curt: pd.DataFrame
    validacio: pd.DataFrame
    prova: pd.DataFrame


def particio_temporal(df: pd.DataFrame, inici_prova: str, setmanes_validacio: int) -> Particio:
    """Divideix les dades d'un edifici en entrenament / validació / prova."""
    t_prova = pd.Timestamp(inici_prova)
    t_val = t_prova - pd.Timedelta(weeks=setmanes_validacio)
    entrenament = df[df["timestamp"] < t_prova]
    return Particio(
        entrenament=entrenament,
        entrenament_curt=entrenament[entrenament["timestamp"] < t_val],
        validacio=entrenament[entrenament["timestamp"] >= t_val],
        prova=df[df["timestamp"] >= t_prova],
    )


def plecs_origen_mobil(entrenament: pd.DataFrame, n_plecs: int, setmanes_plec: int = 6):
    """Genera parelles (entrenament, validació) amb origen mòbil, de la més antiga a la més recent."""
    fi = entrenament["timestamp"].max()
    for k in range(n_plecs, 0, -1):
        tall = fi - pd.Timedelta(weeks=setmanes_plec * k)
        tall_fi = tall + pd.Timedelta(weeks=setmanes_plec)
        tr = entrenament[entrenament["timestamp"] < tall]
        va = entrenament[(entrenament["timestamp"] >= tall) & (entrenament["timestamp"] < tall_fi)]
        if len(tr) > 24 * 7 * 8 and len(va) > 0:
            yield tr, va


def files_valides(df: pd.DataFrame, variables: list[str]) -> pd.DataFrame:
    """Elimina files sense objectiu (consum descartat per la neteja) o sense variables."""
    return df.dropna(subset=["consum_kwh", *variables])
