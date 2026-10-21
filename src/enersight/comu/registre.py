"""
EnerSight · Utilitats comunes — Registre (logging) de l'execució
================================================================
Responsable: Mario Pareja Nieto (requisit RF13)

Cada execució del pipeline deixa un fitxer de log a logs/ amb data i hora, i
una taula resum (etapes, recomptes, temps) en format JSON que es fa servir com a
evidència per al seguiment de l'indicador "temps d'execució < 30 min" (RNF02).
"""

from __future__ import annotations

import json
import logging
import time
from contextlib import contextmanager
from datetime import datetime
from pathlib import Path

_FORMAT = "%(asctime)s | %(levelname)-7s | %(name)s | %(message)s"


def configurar_registre(dir_logs: Path, nivell: int = logging.INFO) -> Path:
    """Configura el logging a consola i a fitxer. Retorna la ruta del fitxer."""
    dir_logs.mkdir(parents=True, exist_ok=True)
    fitxer = dir_logs / f"pipeline_{datetime.now():%Y%m%d_%H%M%S}.log"
    arrel = logging.getLogger()
    arrel.setLevel(nivell)
    # Evitem duplicar handlers si es crida més d'una vegada (p. ex. als tests).
    for h in list(arrel.handlers):
        arrel.removeHandler(h)
    for handler in (logging.StreamHandler(), logging.FileHandler(fitxer, encoding="utf-8")):
        handler.setFormatter(logging.Formatter(_FORMAT))
        arrel.addHandler(handler)
    return fitxer


class ResumExecucio:
    """Acumula mètriques de cada etapa i les desa en JSON al final."""

    def __init__(self) -> None:
        self.inici = time.perf_counter()
        self.etapes: list[dict] = []

    @contextmanager
    def etapa(self, nom: str):
        log = logging.getLogger("enersight.pipeline")
        log.info("▶ Inici de l'etapa: %s", nom)
        t0 = time.perf_counter()
        info: dict = {"etapa": nom}
        try:
            yield info          # l'etapa hi pot afegir recomptes (files, edificis...)
            info["estat"] = "ok"
        except Exception as exc:  # es registra i es torna a llançar
            info["estat"] = f"error: {exc}"
            raise
        finally:
            info["segons"] = round(time.perf_counter() - t0, 2)
            self.etapes.append(info)
            log.info("■ Fi de l'etapa %s (%.1f s)", nom, info["segons"])

    def desar(self, ruta: Path) -> None:
        resum = {
            "data": datetime.now().isoformat(timespec="seconds"),
            "segons_totals": round(time.perf_counter() - self.inici, 2),
            "etapes": self.etapes,
        }
        ruta.parent.mkdir(parents=True, exist_ok=True)
        ruta.write_text(json.dumps(resum, indent=2, ensure_ascii=False, default=str), encoding="utf-8")
