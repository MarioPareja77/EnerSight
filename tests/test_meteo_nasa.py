"""Proves aïllades del client NASA, sense dependències de futurs mòduls."""

from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

from enersight.variables.meteo import (
    COLUMNES, descarregar_nasa_power, parsejar_resposta_nasa,
)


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


def test_parseig_dates_buits_i_columnes(resposta_nasa):
    df = parsejar_resposta_nasa(resposta_nasa, "prova")
    assert list(df.columns) == COLUMNES
    assert df["timestamp"].tolist() == list(pd.date_range("2016-01-01", periods=2, freq="h"))
    assert df["temperatura"].iloc[0] == 12.5
    assert pd.isna(df["temperatura"].iloc[1])
    assert df["site_id"].eq("prova").all()
    assert df["font"].eq("nasa_power").all()


def test_segona_consulta_no_fa_peticio(resposta_nasa, configuracio, tmp_path):
    resposta = Mock()
    resposta.json.return_value = resposta_nasa
    with patch("enersight.variables.meteo.requests.get", return_value=resposta) as get:
        primer = descarregar_nasa_power("prova", 41.4, 2.2, configuracio, tmp_path)
    assert get.call_count == 1
    assert get.call_args.kwargs["params"]["time-standard"] == "LST"
    with patch("enersight.variables.meteo.requests.get", side_effect=AssertionError("No s'ha de consultar la xarxa")):
        segon = descarregar_nasa_power("prova", 41.4, 2.2, configuracio, tmp_path)
    pd.testing.assert_frame_equal(primer, segon)


def test_canvi_de_consulta_no_reutilitza_cache(resposta_nasa, configuracio, tmp_path):
    resposta = Mock()
    resposta.json.return_value = resposta_nasa
    with patch("enersight.variables.meteo.requests.get", return_value=resposta) as get:
        descarregar_nasa_power("prova", 41.4, 2.2, configuracio, tmp_path)
        descarregar_nasa_power("prova", 42.4, 2.2, configuracio, tmp_path)
        configuracio = {**configuracio, "parametres": ["T2M"]}
        descarregar_nasa_power("prova", 42.4, 2.2, configuracio, tmp_path)
    assert get.call_count == 3


@pytest.mark.parametrize("error_http", [True, False])
def test_errors_no_es_desen_a_cache(error_http, configuracio, tmp_path):
    resposta = Mock()
    if error_http:
        resposta.raise_for_status.side_effect = requests.HTTPError("Error de prova")
        error = requests.HTTPError
    else:
        resposta.json.return_value = {"messages": ["Resposta invàlida"]}
        error = KeyError
    with patch("enersight.variables.meteo.requests.get", return_value=resposta):
        with pytest.raises(error):
            descarregar_nasa_power("prova", 41.4, 2.2, configuracio, tmp_path)
    assert list(tmp_path.glob("*.json")) == []
