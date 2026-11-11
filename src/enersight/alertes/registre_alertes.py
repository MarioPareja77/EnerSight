"""
EnerSight · M5 — Persistència i exportació de les alertes
=========================================================
Responsable: Ainoa Piudo Cabello (tasca 3.4.2 · requisits RF09 i RF12)

Les alertes es desen a la taula 'alerts' de SQLite (esquema definit per Mario a
comu/emmagatzematge.py) amb marca de temps, edifici, gravetat i estat, i es
poden exportar a CSV des del tauler o des de la línia d'ordres.
"""

from __future__ import annotations

from pathlib import Path

import pandas as pd

# desar_sql i llegir_sql: funcions de la capa comuna per escriure i consultar SQLite.
from ..comu.emmagatzematge import desar_sql, llegir_sql


def desar_alertes(alertes: pd.DataFrame, ruta_db: Path, model: str) -> None:
    """Desa les alertes a la taula 'alerts' (substitueix el que hi hagués abans)."""
    taula = alertes.copy()                    # no toquem el DataFrame original
    taula["inici"] = taula["inici"].astype(str)   # SQLite desa les dates com a text
    taula["fi"] = taula["fi"].astype(str)
    taula["model"] = model                    # quin model ha generat les prediccions
    taula["estat"] = "oberta"                 # estat inicial de cada alerta
    desar_sql(taula, "alerts", ruta_db, substituir=True)


def carregar_alertes(ruta_db: Path, edifici: str | None = None) -> pd.DataFrame:
    """Llegeix les alertes de SQLite, totes o només les d'un edifici."""
    # El '?' és un paràmetre: així el valor de l'edifici es passa de forma segura.
    consulta = "SELECT * FROM alerts" + (" WHERE building_id = ?" if edifici else "") + " ORDER BY inici"
    df = llegir_sql(consulta, ruta_db, (edifici,) if edifici else ())
    # Tornem a convertir el text en dates reals.
    for col in ("inici", "fi"):
        df[col] = pd.to_datetime(df[col])
    return df


def exportar_csv(alertes: pd.DataFrame, ruta: Path) -> Path:
    """Exporta les alertes a un CSV (amb 2 decimals) i retorna la ruta."""
    ruta.parent.mkdir(parents=True, exist_ok=True)   # crea la carpeta si no existeix
    alertes.to_csv(ruta, index=False, float_format="%.2f")
    return ruta


def resum_alertes(alertes: pd.DataFrame) -> pd.DataFrame:
    """Recompte d'alertes per edifici i gravetat (per a l'informe d'alertes)."""
    if alertes.empty:
        return pd.DataFrame(columns=["building_id", "atencio", "critica", "total", "exces_kwh"])
    # Una fila per edifici i una columna per gravetat, comptant alertes.
    taula = alertes.pivot_table(index="building_id", columns="gravetat", values="hores", aggfunc="count", fill_value=0)
    # Si no hi ha cap alerta d'un tipus, la columna no existiria: la creem a 0.
    for col in ("atencio", "critica"):
        if col not in taula:
            taula[col] = 0
    taula["total"] = taula["atencio"] + taula["critica"]
    # Suma dels kWh desviats de cada edifici.
    taula["exces_kwh"] = alertes.groupby("building_id")["exces_kwh"].sum().round(1)
    return taula.reset_index()[["building_id", "atencio", "critica", "total", "exces_kwh"]]