"""
EnerSight · M1 — Generador de dades de demostració (format BDG2)
================================================================
Responsable: Mario Pareja Nieto (suport a la tasca 3.1.1)

Genera un conjunt de dades sintètic amb exactament la mateixa estructura que
BDG2 (electricitat en format ample, metadades i meteorologia). Serveix per:

  * executar el pipeline complet sense connexió a Internet (mode: demo);
  * les proves automàtiques (pytest), que han de ser ràpides i deterministes;
  * provar les alertes: s'hi injecten anomalies conegudes al període de prova
    (consum anòmal nocturn i una caiguda de consum), de manera que podem
    comprovar que el sistema les detecta (objectiu OE5).
"""

from __future__ import annotations

import numpy as np
import pandas as pd

USOS = ["education", "office"]
NOMS = ["Alba", "Bruna", "Carles", "Dani", "Eva", "Ferran", "Gina", "Hug", "Iris", "Jan"]
COORDS = {"Panther": (28.52, -81.38, "US/Eastern"), "Fox": (33.42, -111.93, "US/Mountain"),
          "Rat": (38.90, -77.04, "US/Eastern"), "Robin": (51.51, -0.13, "Europe/London")}


def _temperatura(index: pd.DatetimeIndex, mitjana: float, rng: np.random.Generator) -> np.ndarray:
    dia_any = index.dayofyear.to_numpy()
    hora = index.hour.to_numpy()
    estacional = -9 * np.cos(2 * np.pi * (dia_any - 15) / 365.25)
    diaria = -4 * np.cos(2 * np.pi * (hora - 4) / 24)
    return mitjana + estacional + diaria + rng.normal(0, 1.5, len(index))


def generar_demo(llocs: list[str], edificis_per_lloc: int, llavor: int = 42):
    """Retorna (electricitat_ample, metadades, meteo) amb format BDG2."""
    rng = np.random.default_rng(llavor)
    index = pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h")
    hora = index.hour.to_numpy()
    dow = index.dayofweek.to_numpy()
    laborable = dow < 5

    ample = {"timestamp": index}
    files_meta, files_meteo = [], []
    k = 0
    for lloc in llocs:
        lat, lng, tz = COORDS.get(lloc, (40.0, -3.0, "US/Eastern"))
        temp = _temperatura(index, 22 if lat < 35 else 13, rng)
        files_meteo.append(pd.DataFrame({
            "timestamp": index, "site_id": lloc, "airTemperature": temp.round(1),
            "cloudCoverage": rng.integers(0, 9, len(index)).astype(float),
            "dewTemperature": (temp - rng.uniform(2, 8, len(index))).round(1),
            "precipDepth1HR": np.where(rng.random(len(index)) < 0.05, rng.uniform(0, 8, len(index)), 0.0).round(1),
            "precipDepth6HR": np.nan, "seaLvlPressure": 1015.0, "windDirection": 0.0,
            "windSpeed": rng.uniform(0, 6, len(index)).round(1),
        }))
        for _ in range(edificis_per_lloc):
            us = USOS[k % len(USOS)]
            nom = f"{lloc}_{us}_{NOMS[k % len(NOMS)]}"
            base = rng.uniform(40, 160)
            # Ocupació: horari lectiu/laboral de 8 a 18 h els dies feiners.
            ocupacio = ((hora >= 8) & (hora <= 18) & laborable).astype(float)
            clima = 0.025 * np.abs(temp - 18) * base           # climatització
            consum = base * (0.35 + 0.65 * ocupacio) + clima + rng.normal(0, 0.04 * base, len(index))
            # Anomalies injectades al període de prova (oct–des 2017)
            anom1 = (index >= "2017-10-17 20:00") & (index < "2017-10-18 06:00")
            anom2 = (index >= "2017-11-20 09:00") & (index < "2017-11-20 17:00")
            consum = np.where(anom1, consum + 0.9 * base, consum)    # climatització encesa de nit
            consum = np.where(anom2, consum * 0.25, consum)          # avaria / tall
            # Problemes de qualitat típics: buits i zeros sostinguts
            consum[rng.choice(len(index), 60, replace=False)] = np.nan
            inici_zeros = rng.integers(500, 8000)
            consum[inici_zeros:inici_zeros + 30] = 0.0
            ample[nom] = np.round(consum, 3)
            files_meta.append({
                "building_id": nom, "site_id": lloc, "primaryspaceusage": us.capitalize(),
                "sqm": round(rng.uniform(1500, 12000), 1), "yearbuilt": float(rng.integers(1950, 2012)),
                "lat": lat, "lng": lng, "timezone": tz, "electricity": "Yes",
            })
            k += 1
    return pd.DataFrame(ample), pd.DataFrame(files_meta), pd.concat(files_meteo, ignore_index=True)
