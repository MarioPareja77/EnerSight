"""
EnerSight · Utilitats comunes — Càrrega de la configuració
=========================================================
Responsable: Mario Pareja Nieto (tasca 2.1 · entorn i arquitectura)

Llegeix config.yaml i el posa a disposició de tots els mòduls. Les rutes es
resolen respecte de l'arrel del projecte i es poden sobreescriure amb variables
d'entorn (ENERSIGHT_CONFIG, ENERSIGHT_MODE), cosa que permet executar el mateix
codi en local, a la VM o en un contenidor sense tocar el fitxer (RNF07).
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import yaml

# Arrel del repositori: src/enersight/comu/config.py -> pujem tres nivells.
ARREL_PROJECTE = Path(__file__).resolve().parents[3]


@dataclass
class Config:
    """Embolcall lleuger del diccionari de configuració."""

    dades: dict[str, Any] = field(default_factory=dict)
    arrel: Path = ARREL_PROJECTE
    crear_directoris: bool = True

    # --- Accés genèric ---------------------------------------------------
    def __getitem__(self, clau: str) -> Any:
        return self.dades[clau]

    def get(self, clau: str, per_defecte: Any = None) -> Any:
        return self.dades.get(clau, per_defecte)

    # --- Dreceres d'ús freqüent ------------------------------------------
    @property
    def mode(self) -> str:
        return os.environ.get("ENERSIGHT_MODE", self.dades.get("mode", "demo"))

    @property
    def llavor(self) -> int:
        return int(self.dades.get("llavor", 42))

    def ruta(self, nom: str) -> Path:
        """Resol la ruta; només crea carpetes si la configuració ho permet."""
        ruta = Path(self.dades["rutes"][nom])
        if not ruta.is_absolute():
            ruta = self.arrel / ruta
        # Si és un fitxer (té extensió) creem el directori pare; si no, el propi directori.
        if self.crear_directoris:
            (ruta.parent if ruta.suffix else ruta).mkdir(parents=True, exist_ok=True)
        return ruta


def carregar_config(ruta: str | Path | None = None, *, crear_directoris: bool = True) -> Config:
    """Carrega la configuració des de `ruta`, ENERSIGHT_CONFIG o config.yaml."""
    ruta = Path(ruta or os.environ.get("ENERSIGHT_CONFIG", ARREL_PROJECTE / "config.yaml"))
    with open(ruta, encoding="utf-8") as f:
        dades = yaml.safe_load(f) or {}
    return Config(dades=dades, arrel=ruta.resolve().parent, crear_directoris=crear_directoris)
