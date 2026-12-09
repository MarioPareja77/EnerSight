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


def test_pipeline_atura_models_si_variables_invalides(taula_integrada, tmp_path, monkeypatch):
    """PA-03: el rebuig de M3 arriba a l'orquestrador abans d'entrenar."""
    from unittest.mock import Mock

    import yaml

    from enersight import pipeline
    from enersight.comu.emmagatzematge import desar_sql, escriure_taula, existeix_taula

    df = taula_integrada
    lectures = df[["building_id", "timestamp", "consum_kwh"]].copy()
    lectures.loc[0, "consum_kwh"] = -10.0
    meta = df[["building_id", "site_id", "pais", "superficie_m2", "us_principal"]].drop_duplicates()
    meta = meta.assign(lat=41.0, lng=2.0)
    meteo = df[["site_id", "timestamp"]].drop_duplicates().assign(
        airTemperature=20.0, dewTemperature=10.0, cloudCoverage=4.0, precipDepth1HR=0.0,
    )
    proc = tmp_path / "data/processed"
    escriure_taula(lectures, proc / "readings.parquet")
    escriure_taula(meteo, proc / "weather_bdg2.parquet")
    desar_sql(meta, "buildings", tmp_path / "data/enersight.db")
    config = tmp_path / "config.yaml"
    config.write_text(yaml.safe_dump({
        "mode": "demo", "meteo": {"font": "bdg2"},
        "rutes": {"dades_processades": "data/processed", "dades_brutes": "data/raw",
                  "sqlite": "data/enersight.db", "informes": "data/informes", "logs": "logs"},
    }), encoding="utf-8")
    # Les entrades d'ingesta ja són al directori temporal. La resta del flux
    # de variables és real: meteorologia, construcció, validació i informe.
    monkeypatch.setitem(pipeline.FUNCIONS, "ingesta", lambda cfg, info: None)
    models, alertes = Mock(), Mock()
    monkeypatch.setitem(pipeline.FUNCIONS, "models", models)
    monkeypatch.setitem(pipeline.FUNCIONS, "alertes", alertes)
    monkeypatch.setattr(pipeline, "configurar_registre", lambda ruta: ruta / "pipeline.log")

    assert pipeline.main(["--config", str(config)]) == 1
    models.assert_not_called()
    alertes.assert_not_called()
    assert not existeix_taula(proc / "features.parquet")
    informe = json.loads((tmp_path / "data/informes/validacio_variables.json").read_text(encoding="utf-8"))
    assert any(r["comprovacio"] == "Consum objectiu" and r["estat"] == "ERROR" for r in informe)
    resum = json.loads((tmp_path / "logs/darrera_execucio.json").read_text(encoding="utf-8"))
    assert [e["etapa"] for e in resum["etapes"]] == ["ingesta", "variables"]
    assert resum["etapes"][-1]["estat"].startswith("error:")
