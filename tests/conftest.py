"""Dades de prova compartides de meteorologia, sense dependències d'ingesta.

Cada prova rep les seves dades per evitar modificacions compartides.
No cal descarregar dades ni disposar dels futurs mòduls de dades demo.
"""

import numpy as np
import pandas as pd
import pytest
import requests


@pytest.fixture(autouse=True)
def sense_peticions_http(monkeypatch):
    """Les proves han de simular els serveis externs, no consultar-los."""
    def bloquejar(*args, **kwargs):
        raise AssertionError("Petició HTTP real durant una prova: simula la resposta")
    monkeypatch.setattr(requests.sessions.Session, "request", bloquejar)


@pytest.fixture
def resposta_nasa():
    return {"properties": {"parameter": {
        "T2M": {"2016010101": -999.0, "2016010100": 12.5},
        "RH2M": {"2016010101": 82.0, "2016010100": 80.0},
        "ALLSKY_SFC_SW_DWN": {"2016010101": 0.0, "2016010100": 0.0},
        "PRECTOTCORR": {"2016010101": 0.0, "2016010100": 0.1},
    }}}


@pytest.fixture
def configuracio():
    return {
        "url_api": "https://power.larc.nasa.gov/api/temporal/hourly/point",
        "parametres": ["T2M", "RH2M", "ALLSKY_SFC_SW_DWN", "PRECTOTCORR"],
        "comunitat": "RE", "timeout_s": 60,
    }


@pytest.fixture
def meteo_bdg2():
    return pd.DataFrame({
        "site_id": ["prova"] * 3,
        "timestamp": pd.to_datetime([
            "2016-06-21 00:00", "2016-06-21 12:00", "2016-06-21 13:00",
        ]),
        "airTemperature": [20.0, 30.0, 30.0],
        "dewTemperature": [20.0, 10.0, 10.0],
        "cloudCoverage": [0.0, 0.0, 8.0],
        "precipDepth1HR": [-1.0, 0.0, np.nan],
    })
