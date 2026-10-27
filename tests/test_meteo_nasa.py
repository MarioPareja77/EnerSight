"""Proves aïllades del client NASA, sense dependències de futurs mòduls."""

from unittest.mock import Mock, patch

import pandas as pd
import pytest
import requests

from enersight.variables.meteo import descarregar_nasa_power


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
