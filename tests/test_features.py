"""Unions de la taula base i correspondència temporal de les variables."""

import numpy as np
import pandas as pd
import pytest

from enersight.variables.features import VARIABLES_BASE, VARIABLES_HISTORIC, VARIABLES_MODEL, construir_features


@pytest.fixture
def dades_features():
    dates = pd.to_datetime(["2016-12-25 10:00", "2016-12-27 10:00", "2017-01-03 10:00"])
    lectures = pd.DataFrame({
        "building_id": ["a"] * 3 + ["b"] * 3,
        "timestamp": list(dates) * 2,
        "consum_kwh": [10., 20., 30., 100., 200., 300.],
    })
    buildings = pd.DataFrame({
        "building_id": ["a", "b"], "site_id": ["lloc", "lloc"],
        "pais": ["US", "GB"], "superficie_m2": [100., 200.],
        "us_principal": ["Education", "Office"],
    })
    meteo = pd.DataFrame({
        "site_id": "lloc", "timestamp": dates, "temperatura": [10., 20., 30.],
        "humitat": 50., "radiacio": 100., "precipitacio": 0., "font": "bdg2",
    })
    return lectures, buildings, meteo


def test_features_base_conserva_files_i_entrades(dades_features):
    originals = [df.copy(deep=True) for df in dades_features]
    df = construir_features(*dades_features)
    assert len(df) == 6
    assert not df.duplicated(["building_id", "timestamp"]).any()
    assert set(VARIABLES_BASE) <= set(df.columns)
    assert VARIABLES_MODEL == VARIABLES_BASE + VARIABLES_HISTORIC
    assert set(VARIABLES_HISTORIC) <= set(df.columns)
    assert df["font"].eq("bdg2").all()
    assert df.loc[0, "festiu"] == 1
    assert df.loc[0, "hdh"] == pytest.approx(5.5)
    assert df.loc[1, "cdh"] == pytest.approx(2.)
    for original, actual in zip(originals, dades_features):
        pd.testing.assert_frame_equal(original, actual)


def test_retard_setmana_exacta_amb_buits(dades_features):
    df = construir_features(*dades_features)
    assert df["consum_setmana_anterior"].iloc[:2].isna().all()
    assert df.loc[2, "consum_setmana_anterior"] == 20
    assert df.loc[5, "consum_setmana_anterior"] == 200


def test_mitjana_24hores_no_24files(dades_features):
    lectures, buildings, meteo = dades_features
    dates = pd.to_datetime(["2016-01-01 00:00", "2016-01-01 01:00", "2016-01-02 00:00"])
    lectures = lectures.iloc[:3].copy()
    lectures["timestamp"] = dates
    meteo = meteo.copy()
    meteo["timestamp"] = dates
    df = construir_features(lectures, buildings, meteo)
    assert df["temp_mitjana_24h"].tolist() == [10., 15., 25.]


@pytest.mark.parametrize("taula", [0, 1, 2])
def test_rebutja_claus_duplicades(dades_features, taula):
    dades = list(dades_features)
    dades[taula] = pd.concat([dades[taula], dades[taula].iloc[:1]])
    with pytest.raises(ValueError, match="duplicades"):
        construir_features(*dades)


def test_meteo_absent_es_conserva_com_a_buit(dades_features):
    lectures, buildings, meteo = dades_features
    df = construir_features(lectures, buildings, meteo.iloc[:1])
    assert len(df) == len(lectures)
    assert df["temperatura"].isna().sum() == 4
    assert df.loc[1, ["cdh", "hdh"]].isna().all()


def test_edifici_sense_metadades_i_pais_per_defecte(dades_features, caplog):
    lectures, buildings, meteo = dades_features
    with pytest.raises(ValueError, match="sense metadades"):
        construir_features(lectures, buildings.iloc[:1], meteo)
    buildings = buildings.copy()
    buildings.loc[0, "pais"] = np.nan
    df = construir_features(lectures, buildings, meteo, pais_per_defecte="IE")
    assert df.loc[df["building_id"] == "a", "pais"].eq("IE").all()
    assert "País absent" in caplog.text
