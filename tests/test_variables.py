"""Primeres comprovacions de M3: resposta NASA i humitat relativa (tasca 4.1)."""

import numpy as np
import pandas as pd
import pytest

from enersight.variables.meteo import (
    COLUMNES, humitat_relativa, parsejar_resposta_nasa,
)
from enersight.variables.features import calcular_nivell_recent


def test_parseig_resposta_nasa_power(resposta_nasa):
    df = parsejar_resposta_nasa(resposta_nasa, "prova")
    assert list(df.columns) == COLUMNES
    assert df["timestamp"].tolist() == list(
        pd.date_range("2016-01-01", periods=2, freq="h")
    )
    assert df["temperatura"].iloc[0] == 12.5
    assert pd.isna(df["temperatura"].iloc[1])
    assert df["site_id"].eq("prova").all()
    assert df["font"].eq("nasa_power").all()


def test_humitat_relativa_magnus():
    assert humitat_relativa(20.0, 20.0) == pytest.approx(100.0)
    assert 0 < humitat_relativa(30.0, 10.0) < 40
    assert np.isnan(humitat_relativa(np.nan, 10.0))


def test_nivell_recent_robust_a_una_setmana_anomala():
    dates = pd.date_range("2016-01-01", periods=24 * 50, freq="h")
    lectures = pd.DataFrame({"building_id": "a", "timestamp": dates, "consum_kwh": 10.})
    # Una setmana completa anòmala no ha de dominar les quatre referències.
    lectures.loc[lectures["timestamp"].between(dates[24 * 28], dates[24 * 35 - 1]), "consum_kwh"] = 1000.
    resultat = calcular_nivell_recent(lectures)
    assert resultat.loc[24 * 35, "consum_hora_setmana_4s"] == pytest.approx(10.)
    assert lectures.loc[24 * 28, "consum_kwh"] == 1000.


def test_nivell_recent_finestres_exactes_i_periode_inicial():
    dates = pd.date_range("2016-01-01", periods=24 * 40, freq="h")
    lectures = pd.DataFrame({"building_id": "a", "timestamp": dates, "consum_kwh": np.arange(len(dates)) + 1.})
    original = lectures.copy(deep=True)
    resultat = calcular_nivell_recent(lectures)
    assert resultat.loc[:167, "consum_hora_setmana_4s"].isna().all()
    assert resultat.loc[:334, "consum_mitja_28d"].isna().all()
    assert resultat.loc[335, "consum_mitja_28d"] == pytest.approx(84.5)
    assert resultat.loc[840, "consum_hora_setmana_4s"] == pytest.approx(421.)
    # Finestra (dia 0, dia 28]: valors horaris 2..673.
    assert resultat.loc[840, "consum_mitja_28d"] == pytest.approx(337.5)
    pd.testing.assert_frame_equal(original, lectures)


def test_nivell_recent_no_utilitza_dades_de_la_setmana_mes_recent():
    dates = pd.date_range("2016-01-01", periods=24 * 45, freq="h")
    lectures = pd.DataFrame({"building_id": "a", "timestamp": dates, "consum_kwh": np.arange(len(dates)) + 1.})
    abans = calcular_nivell_recent(lectures)
    objectiu = 24 * 35
    lectures.loc[lectures["timestamp"] > dates[objectiu] - pd.Timedelta(weeks=1), "consum_kwh"] = 1e6
    despres = calcular_nivell_recent(lectures)
    pd.testing.assert_series_equal(abans.loc[objectiu], despres.loc[objectiu])


def test_nivell_recent_amb_hora_absent_i_edificis_separats():
    dates = pd.date_range("2016-01-01", periods=24 * 45, freq="h")
    objectiu = dates[24 * 35]
    parts = []
    for edifici, nivell in [("a", 10.), ("b", 100.)]:
        parts.append(pd.DataFrame({"building_id": edifici, "timestamp": dates, "consum_kwh": nivell}))
    lectures = pd.concat(parts, ignore_index=True)
    lectures = lectures[lectures["timestamp"] != objectiu - pd.Timedelta(weeks=1)].sample(frac=1, random_state=7)
    resultat = calcular_nivell_recent(lectures)
    for edifici, nivell in [("a", 10.), ("b", 100.)]:
        fila = (lectures["building_id"] == edifici) & (lectures["timestamp"] == objectiu)
        assert resultat.loc[fila, "consum_hora_setmana_4s"].iloc[0] == pytest.approx(nivell)
        assert resultat.loc[fila, "consum_mitja_28d"].iloc[0] == pytest.approx(nivell)
