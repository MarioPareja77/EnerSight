"""Integració M3 amb dades controlades i sense dependència de fitxers locals."""

import json
import sys
from unittest.mock import patch

import numpy as np
import pandas as pd
import pytest
import requests

from enersight.variables.features import VARIABLES_MODEL, construir_features
from enersight.variables.meteo import obtenir_meteo
from enersight.variables.validacio import desar_informe, main, validar_features


@pytest.fixture
def taula_integrada(tmp_path):
    dates = pd.date_range("2016-01-01", periods=24 * 50, freq="h")
    lectures, meteo = [], []
    for edifici, lloc, nivell in [("a", "lloc_us", 10.), ("b", "lloc_gb", 100.)]:
        lectures.append(pd.DataFrame({"building_id": edifici, "timestamp": dates, "consum_kwh": nivell}))
        meteo.append(pd.DataFrame({
            "site_id": lloc, "timestamp": dates, "airTemperature": 20.,
            "dewTemperature": 10., "cloudCoverage": 4., "precipDepth1HR": 0.,
        }))
    meta = pd.DataFrame({
        "building_id": ["a", "b"], "site_id": ["lloc_us", "lloc_gb"],
        "pais": ["US", "GB"], "superficie_m2": [100., 200.],
        "us_principal": ["Education", "Office"], "lat": [41., 51.], "lng": [2., 0.],
    })
    with patch("enersight.variables.meteo.descarregar_nasa_power", side_effect=requests.ConnectionError("NASA simulada fora de servei")):
        temps = obtenir_meteo(meta, pd.concat(meteo), {"font": "nasa_power"}, tmp_path / "cache")
    return construir_features(pd.concat(lectures), meta, temps)


def test_integracio_meteo_features_validacio(taula_integrada, tmp_path):
    df = taula_integrada
    assert len(df) == 2 * 24 * 50
    assert not df.duplicated(["building_id", "timestamp"]).any()
    assert set(VARIABLES_MODEL) <= set(df.columns)
    assert df["font"].eq("bdg2").all()
    assert df.loc[df["building_id"] == "a", "consum_mitja_28d"].dropna().eq(10.).all()
    assert df.loc[df["building_id"] == "b", "consum_mitja_28d"].dropna().eq(100.).all()
    resultats = validar_features(df)
    assert all(r["estat"] == "OK" for r in resultats)
    assert desar_informe(resultats, tmp_path / "informe")
    assert json.loads((tmp_path / "informe/validacio_variables.json").read_text(encoding="utf-8")) == resultats


@pytest.mark.parametrize("invalid", [False, True])
def test_cli_validacio_codi_sortida_i_informes(taula_integrada, tmp_path, monkeypatch, invalid):
    df = taula_integrada.copy()
    if invalid:
        df["humitat"] = np.nan
    entrada = tmp_path / "features.csv.gz"
    df.to_csv(entrada, index=False)
    sortida = tmp_path / "resultats"
    monkeypatch.setattr(sys, "argv", ["validacio", str(entrada), "--sortida", str(sortida)])
    with pytest.raises(SystemExit) as exc:
        main()
    assert exc.value.code == (1 if invalid else 0)
    assert (sortida / "validacio_variables.md").exists()
    resultats = json.loads((sortida / "validacio_variables.json").read_text(encoding="utf-8"))
    assert any(r["estat"] == "ERROR" for r in resultats) == invalid
