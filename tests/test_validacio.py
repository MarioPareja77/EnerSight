"""Validació de qualitat i correccions meteorològiques de la tasca 3.2.4."""

import json
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest

from enersight.variables.features import construir_features
from enersight.variables.meteo import completar_buits, eliminar_valors_impossibles, obtenir_meteo
from enersight.variables.validacio import desar_informe, validar_features


@pytest.fixture
def features_valides():
    dates = pd.date_range("2016-12-25", periods=48, freq="h")
    lectures = pd.DataFrame({"building_id": "a", "timestamp": dates, "consum_kwh": 10.})
    meta = pd.DataFrame({"building_id": ["a"], "site_id": ["prova"], "pais": ["US"], "superficie_m2": [100.], "us_principal": ["Office"]})
    meteo = pd.DataFrame({"site_id": "prova", "timestamp": dates, "temperatura": 20., "humitat": 50., "radiacio": 0., "precipitacio": 0., "font": "bdg2"})
    return construir_features(lectures, meta, meteo)


def estats(df):
    return {r["comprovacio"]: r["estat"] for r in validar_features(df)}


def test_validacio_correcta_i_informe(features_valides, tmp_path):
    original = features_valides.copy(deep=True)
    resultats = validar_features(features_valides)
    assert all(r["estat"] == "OK" or (
        r["comprovacio"] == "Buits a les variables de nivell recent" and r["estat"] == "AVIS"
    ) for r in resultats)  # mostra de 48 h: historial encara insuficient
    assert desar_informe(resultats, tmp_path)
    assert json.loads((tmp_path / "validacio_variables.json").read_text(encoding="utf-8")) == resultats
    assert "| Comprovació | Estat |" in (tmp_path / "validacio_variables.md").read_text(encoding="utf-8")
    pd.testing.assert_frame_equal(features_valides, original)


def test_detecta_duplicats_salts_i_no_confongui_ordre(features_valides):
    assert estats(pd.concat([features_valides, features_valides.iloc[:1]]))["Duplicats (edifici, hora)"] == "ERROR"
    assert estats(features_valides.drop(index=1))["Continuïtat horària"] == "ERROR"
    assert estats(features_valides.sample(frac=1, random_state=4))["Continuïtat horària"] == "OK"


def test_absencies_i_calendaris_incoherents(features_valides):
    features_valides["temperatura"] = np.nan
    features_valides.loc[0, "hora"] = 99
    features_valides.loc[0, "laborable"] = 1
    features_valides.loc[0, "hora_sin"] = np.inf
    resultat = estats(features_valides)
    assert resultat["Buits a les variables del model"] == "ERROR"
    assert resultat["Calendari respecte de timestamp"] == "ERROR"
    assert resultat["Coherència laborable/festiu"] == "ERROR"
    assert resultat["Codificació cíclica hora"] == "ERROR"


@pytest.mark.parametrize("buit", [True, False])
def test_entrada_incompleta_dona_error_sense_excepcio(features_valides, buit):
    df = features_valides.iloc[:0] if buit else features_valides.drop(columns="humitat")
    assert validar_features(df)[0]["estat"] == "ERROR"


def test_suposicions_visibles_i_informe_buit(features_valides, tmp_path):
    features_valides["font"] = "bdg2_latitud_estimada|precipitacio_assumida"
    assert estats(features_valides)["Suposicions meteorològiques"] == "AVIS"
    assert not desar_informe([], tmp_path)


def test_elimina_invalids_sense_mutar_entrada():
    meteo = pd.DataFrame({"temperatura": [-999., 20.], "humitat": [101., 50.], "radiacio": [np.inf, 0.], "precipitacio": [-2., 0.]})
    original = meteo.copy(deep=True)
    resultat = eliminar_valors_impossibles(meteo)
    assert resultat.iloc[0].isna().all()
    assert resultat.iloc[1].notna().all()
    pd.testing.assert_frame_equal(meteo, original)


def test_precipitacio_totalment_absent_es_marca(meteo_bdg2, tmp_path, caplog):
    meteo_bdg2["precipDepth1HR"] = np.nan
    meta = pd.DataFrame({"site_id": ["prova"], "lat": [41.4], "lng": [2.2]})
    resultat = obtenir_meteo(meta, meteo_bdg2, {"font": "bdg2"}, tmp_path)
    assert resultat["precipitacio"].eq(0).all()
    assert resultat["font"].str.contains("precipitacio_assumida").all()
    assert "no és una observació" in caplog.text


@pytest.mark.parametrize("lat,lng", [(np.nan, 2.2), (41.4, np.nan), (100., 2.2)])
def test_sense_coordenades_no_consulta_nasa(lat, lng, meteo_bdg2, tmp_path):
    meta = pd.DataFrame({"site_id": ["prova"], "lat": [lat], "lng": [lng]})
    with patch("enersight.variables.meteo.descarregar_nasa_power", side_effect=AssertionError("No es pot consultar NASA")):
        resultat = obtenir_meteo(meta, meteo_bdg2, {"font": "nasa_power"}, tmp_path)
    assert not resultat.empty
    if pd.isna(lat) or lat > 90:
        assert resultat["font"].str.contains("latitud_estimada").all()


def test_neteja_abans_interpolar(features_valides):
    meteo = features_valides.iloc[:3][["site_id", "timestamp", "temperatura", "humitat", "radiacio", "precipitacio", "font"]].copy()
    meteo.loc[1, "temperatura"] = 500.
    resultat = completar_buits(meteo)
    assert resultat["temperatura"].tolist() == [20., 20., 20.]


def test_validacio_nivell_recent_no_amaga_buits_posteriors(features_valides):
    dates = pd.date_range("2016-01-01", periods=24 * 40, freq="h")
    llarg = pd.concat([features_valides.iloc[:1]] * len(dates), ignore_index=True)
    llarg["timestamp"] = dates
    assert estats(llarg)["Buits a les variables de nivell recent"] == "ERROR"


def test_validacio_rebutja_historic_invalid_en_periode_inicial(features_valides):
    features_valides.loc[0, "consum_hora_setmana_4s"] = np.inf
    assert estats(features_valides)["Buits a les variables de nivell recent"] == "ERROR"


def test_validacio_historic_no_amaga_un_edifici_sense_dades(features_valides):
    parts = []
    for edifici, hores in [("a", 24 * 200), ("b", 24 * 16)]:
        part = pd.concat([features_valides.iloc[:1]] * hores, ignore_index=True)
        part["building_id"] = edifici
        part["timestamp"] = pd.date_range("2016-01-01", periods=hores, freq="h")
        for columna in ["consum_hora_setmana_4s", "consum_mitja_28d"]:
            part[columna] = 10. if edifici == "a" else np.nan
        parts.append(part)
    assert estats(pd.concat(parts, ignore_index=True))["Buits a les variables de nivell recent"] == "ERROR"
