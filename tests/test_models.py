"""
Proves del mòdul M4 (preparació i mètriques).
Responsable: Ian Flores Fernández · verificació dels requisits RF05–RF07 (tasca 3.3.3)
"""

import numpy as np
import pandas as pd
import pytest

from enersight.models.metriques import calcular_metriques, compleix_ashrae, cv_rmse, mape, nmbe
from enersight.models.preparacio import particio_temporal, plecs_origen_mobil


def test_metriques_casos_coneguts():
    y = np.array([10.0, 20.0, 30.0])
    yhat = np.array([12.0, 18.0, 30.0])
    m = calcular_metriques(y, yhat)
    assert m["mae"] == pytest.approx(4 / 3)
    assert m["rmse"] == pytest.approx(np.sqrt(8 / 3))
    assert cv_rmse(y, y) == 0
    assert nmbe(y, yhat) == pytest.approx(0.0)


def test_mape_ignora_zeros():
    assert mape([0.0, 10.0], [5.0, 11.0]) == pytest.approx(10.0)


def test_criteri_ashrae():
    assert compleix_ashrae(25, -5)
    assert not compleix_ashrae(35, 0)
    assert not compleix_ashrae(20, 12)


def test_particio_temporal_sense_fuga_de_dades():
    ts = pd.date_range("2016-01-01", "2017-12-31 23:00", freq="h")
    df = pd.DataFrame({"timestamp": ts, "consum_kwh": 1.0})
    p = particio_temporal(df, "2017-10-01", 8)
    assert p.entrenament["timestamp"].max() < pd.Timestamp("2017-10-01") <= p.prova["timestamp"].min()
    assert p.entrenament_curt["timestamp"].max() < p.validacio["timestamp"].min()
    assert len(p.entrenament) + len(p.prova) == len(df)


def test_origen_mobil_plecs_ordenats():
    ts = pd.date_range("2016-01-01", "2017-09-30 23:00", freq="h")
    df = pd.DataFrame({"timestamp": ts, "consum_kwh": 1.0})
    plecs = list(plecs_origen_mobil(df, 3))
    assert len(plecs) == 3
    for tr, va in plecs:
        assert tr["timestamp"].max() < va["timestamp"].min()

