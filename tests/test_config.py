"""Resolució de rutes en mode d'escriptura i de lectura del tauler."""

from pathlib import Path
from unittest.mock import patch

from enersight.comu.config import Config, carregar_config


def test_rutes_lectura_no_intenten_escriure(tmp_path):
    cfg = Config({"rutes": {"dades": "data/processed", "db": "data/enersight.db"}}, tmp_path, crear_directoris=False)
    with patch.object(Path, "mkdir", side_effect=OSError(30, "Read-only file system")):
        assert cfg.ruta("dades") == tmp_path / "data/processed"
        assert cfg.ruta("db") == tmp_path / "data/enersight.db"
    assert not (tmp_path / "data").exists()


def test_pipeline_continua_creant_directoris(tmp_path):
    cfg = Config({"rutes": {"dades": "data/processed", "db": "db/enersight.db"}}, tmp_path)
    assert cfg.ruta("dades").is_dir()
    assert cfg.ruta("db").parent.is_dir()
    assert not cfg.ruta("db").exists()


def test_carregar_config_accepta_mode_lectura(tmp_path):
    fitxer = tmp_path / "config.yaml"
    fitxer.write_text("rutes:\n  dades: data/processed\n", encoding="utf-8")
    cfg = carregar_config(fitxer, crear_directoris=False)
    assert cfg.ruta("dades") == tmp_path / "data/processed"
    assert not (tmp_path / "data").exists()
