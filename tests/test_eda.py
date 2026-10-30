"""Comprovacions de qualitat de l'EDA amb casos petits i controlats."""

import json

import numpy as np
import pandas as pd
import pytest

from enersight.variables.eda import generar_eda, preparar_dades


def test_unio_temperatura_no_multiplica_lectures():
    lectures = pd.DataFrame({
        "building_id": ["a", "b"], "timestamp": ["2016-01-01"] * 2,
        "consum_kwh": [1.0, 2.0],
    })
    meta = pd.DataFrame({"building_id": ["a", "b"], "site_id": ["lloc"] * 2})
    meteo = pd.DataFrame({
        "site_id": ["lloc"], "timestamp": ["2016-01-01"], "airTemperature": [10.0],
    })
    resultat = preparar_dades(lectures, meta, meteo)
    assert len(resultat) == 2
    assert resultat["temperatura"].tolist() == [10.0, 10.0]
    with pytest.raises(ValueError, match="duplicada"):
        preparar_dades(lectures, meta, pd.concat([meteo, meteo]))


def test_eda_dia_incomplet_i_hores_absents(tmp_path):
    dates = pd.date_range("2016-01-04", periods=48, freq="h")
    df = pd.DataFrame({
        "building_id": "a", "site_id": "lloc", "timestamp": dates,
        "consum_kwh": [10.0] * 24 + [np.nan] * 24, "temperatura": 15.0,
    }).drop(index=2)
    resultat = generar_eda(df, tmp_path)
    qualitat = pd.read_csv(tmp_path / "qualitat_edificis.csv")
    diari = pd.read_csv(tmp_path / "agregats_diaris.csv")
    assert qualitat.loc[0, "hores_esperades"] == 48
    assert qualitat.loc[0, "completitud_consum"] == pytest.approx(23 / 48)
    assert pd.isna(diari.loc[1, "consum_diari"])
    assert resultat["dies_valids_consum_i_meteo"] == 1
    assert resultat["ratio_dl_dv_ds_dg"] is None  # no hi ha cap de setmana
    assert len(list(tmp_path.glob("*.png"))) == 5
    json.loads((tmp_path / "resum_eda.json").read_text(encoding="utf-8"))


def test_eda_rebutja_duplicats_i_consums_sense_nivell(tmp_path):
    df = pd.DataFrame({
        "building_id": ["a"], "site_id": ["lloc"],
        "timestamp": pd.to_datetime(["2016-01-01"]),
        "consum_kwh": [0.0], "temperatura": [15.0],
    })
    with pytest.raises(ValueError, match="duplicades"):
        generar_eda(pd.concat([df, df]), tmp_path)
    with pytest.raises(ValueError, match="positiu"):
        generar_eda(df, tmp_path)
