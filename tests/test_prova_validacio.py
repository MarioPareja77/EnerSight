"""Evita falsos positius i escriptures a la demostració PA-03 del TEA4."""

import importlib.util
from pathlib import Path

import pandas as pd
import pytest


SPEC = importlib.util.spec_from_file_location(
    "prova_validacio", Path(__file__).resolve().parents[1] / "scripts/prova_validacio.py",
)
prova = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(prova)


@pytest.fixture
def features():
    return prova.features_demo()


def test_detecta_les_dues_injeccions_sense_mutar(features, capsys):
    original = features.copy(deep=True)
    assert prova.provar_validacio(features) == 0
    pd.testing.assert_frame_equal(features, original)
    sortida = capsys.readouterr().out
    assert "Temperatura fora de rang detectada: SI" in sortida
    assert "Duplicats detectats: SI" in sortida


def test_dades_originals_incorrectes_no_donen_fals_exit(features, capsys):
    features.loc[0, "humitat"] = 200.0
    assert prova.provar_validacio(features) == 1
    assert "abans de la injecció" in capsys.readouterr().out


@pytest.mark.parametrize("ignorada", ["temperatura", "Duplicats (edifici, hora)"])
def test_cada_error_injectat_es_obligatori(features, monkeypatch, ignorada):
    validador = prova.validar_features

    def ometre_comprovacio(df):
        return [r for r in validador(df) if ignorada not in r["comprovacio"]]

    monkeypatch.setattr(prova, "validar_features", ometre_comprovacio)
    assert prova.provar_validacio(features) == 1


@pytest.mark.parametrize("nom", ["variables.csv", "variables.csv.gz", "variables.parquet"])
def test_cli_llegeix_sense_canviar_fitxer(features, tmp_path, nom, monkeypatch):
    fitxer = tmp_path / nom
    if fitxer.suffix == ".parquet":
        features.to_parquet(fitxer, index=False)
    else:
        features.to_csv(fitxer, index=False)
    contingut = fitxer.read_bytes()
    monkeypatch.chdir(tmp_path)
    assert prova.main(["--fitxer", str(fitxer)]) == 0
    assert fitxer.read_bytes() == contingut
    assert list(tmp_path.iterdir()) == [fitxer]


def test_fitxer_absent_no_canvia_a_demo(tmp_path, monkeypatch, capsys):
    def demo_prohibida():
        pytest.fail("No s'ha de canviar automàticament a dades sintètiques")

    monkeypatch.setattr(prova, "features_demo", demo_prohibida)
    assert prova.main(["--fitxer", str(tmp_path / "absent.csv")]) == 2
    assert "ERROR de lectura" in capsys.readouterr().err
    assert not list(tmp_path.iterdir())


def test_demo_explicita_sense_efectes_al_disc(tmp_path, monkeypatch, capsys):
    monkeypatch.chdir(tmp_path)
    assert prova.main(["--demo"]) == 0
    assert "MODE DEMO" in capsys.readouterr().out
    assert not list(tmp_path.iterdir())


def test_origen_predeterminat_no_crea_directoris(features, monkeypatch, tmp_path):
    from enersight.comu.config import Config

    def configuracio(*, crear_directoris):
        assert crear_directoris is False
        return Config({"rutes": {"dades_processades": "processed"}}, arrel=tmp_path,
                      crear_directoris=crear_directoris)

    def lectura(ruta):
        assert ruta == tmp_path / "processed/features.parquet"
        return features

    monkeypatch.setattr(prova, "carregar_config", configuracio)
    monkeypatch.setattr(prova, "llegir_taula", lectura)
    assert prova.main([]) == 0
    assert not list(tmp_path.iterdir())
