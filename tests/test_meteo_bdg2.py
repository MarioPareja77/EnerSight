"""Proves de la font alternativa, sense xarxa ni mòduls encara no integrats."""

from unittest.mock import patch

import pandas as pd
import pytest
import requests

from enersight.variables.meteo import (
    COLUMNES, completar_buits, meteo_des_de_bdg2,
    obtenir_meteo, radiacio_estimada,
)


def test_radiacio_nit_i_nuvols():
    dates = pd.Series(pd.to_datetime([
        "2016-06-21 00:00", "2016-06-21 12:00", "2016-06-21 12:00",
    ]))
    radiacio = radiacio_estimada(dates, 41.4, pd.Series([0.0, 0.0, 8.0]))
    assert radiacio[0] == 0
    assert radiacio[1] > radiacio[2] > 0


def test_bdg2_format_i_dades_absents(meteo_bdg2):
    original = meteo_bdg2.copy(deep=True)
    resultat = meteo_des_de_bdg2(meteo_bdg2, {"prova": 41.4})
    assert list(resultat.columns) == COLUMNES
    assert resultat["font"].eq("bdg2").all()
    assert resultat["humitat"].iloc[0] == pytest.approx(100)
    assert resultat["precipitacio"].iloc[0] == 0
    assert pd.isna(resultat["precipitacio"].iloc[-1])
    pd.testing.assert_frame_equal(meteo_bdg2, original)


def test_bdg2_sense_latitud_identifica_estimacio(meteo_bdg2, caplog):
    resultat = meteo_des_de_bdg2(meteo_bdg2, {})
    assert resultat["font"].eq("bdg2_latitud_estimada").all()
    assert "sense latitud" in caplog.text


def test_buits_curts_llargs_i_separacio_per_lloc():
    dates = pd.to_datetime([
        "2016-01-01 00:00", "2016-01-01 02:00", "2016-01-01 06:00",
    ])
    parts = []
    for site, nivell in [("a", 10.0), ("b", 30.0)]:
        parts.append(pd.DataFrame({
            "site_id": site, "timestamp": dates,
            "temperatura": [nivell, nivell + 2, nivell + 6],
            "humitat": 50.0, "radiacio": 0.0, "precipitacio": 0.0,
            "font": "bdg2",
        }))
    resultat = completar_buits(pd.concat(parts), max_interp=1)
    for site, nivell in [("a", 10.0), ("b", 30.0)]:
        grup = resultat[resultat["site_id"] == site].set_index("timestamp")
        assert len(grup) == 7
        assert grup.loc["2016-01-01 01:00", "temperatura"] == pytest.approx(nivell + 1)
        assert grup.loc["2016-01-01 03:00":"2016-01-01 05:00", "temperatura"].isna().all()


def test_fallada_nasa_activa_alternativa(meteo_bdg2, tmp_path, caplog):
    edificis = pd.DataFrame({"site_id": ["prova"], "lat": [41.4], "lng": [2.2]})
    with patch("enersight.variables.meteo.descarregar_nasa_power", side_effect=requests.ConnectionError("sense connexió")):
        resultat = obtenir_meteo(edificis, meteo_bdg2, {"font": "nasa_power"}, tmp_path)
    assert resultat["font"].eq("bdg2").all()
    assert "NASA no disponible" in caplog.text
    assert resultat["temperatura"].notna().any()


def test_font_bdg2_no_consulta_nasa(meteo_bdg2, tmp_path):
    edificis = pd.DataFrame({"site_id": ["prova"], "lat": [41.4], "lng": [2.2]})
    with patch("enersight.variables.meteo.descarregar_nasa_power", side_effect=AssertionError("No s'ha de consultar NASA")):
        resultat = obtenir_meteo(edificis, meteo_bdg2, {"font": "bdg2"}, tmp_path)
    assert len(resultat) == 14


def test_sense_cap_font_dona_error(tmp_path):
    edificis = pd.DataFrame({"site_id": ["prova"], "lat": [41.4], "lng": [2.2]})
    with patch("enersight.variables.meteo.descarregar_nasa_power", side_effect=requests.ConnectionError()):
        with pytest.raises(RuntimeError, match="No hi ha alternativa"):
            obtenir_meteo(edificis, None, {"font": "nasa_power"}, tmp_path)
