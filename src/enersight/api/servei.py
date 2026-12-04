"""
EnerSight · API REST — Capa de servei (sense FastAPI)
=====================================================
Responsable: Ainoa Piudo Cabello (TEA4 · requisit RF14)

Aquí hi ha tota la lògica de les respostes de l'API. No depèn de FastAPI, de
manera que es pot provar amb pytest sense aixecar cap servidor i reutilitza la
mateixa capa de dades que el tauler (dashboard/dades.py). Així el tauler i
l'API sempre mostren les mateixes xifres.

Regles de seguretat i privadesa (RNF05):
  * Mai es retorna l'identificador original de BDG2 (taula map_ids).
  * Els identificadors d'edifici s'han de validar (format ED-000) abans d'usar-los.
  * Les respostes de prediccions tenen un límit de files (config.yaml › api).
"""

from __future__ import annotations

import re
from dataclasses import dataclass

import pandas as pd

from ..alertes.registre_alertes import carregar_alertes
from ..comu.config import Config
from ..dashboard.dades import DadesTauler, carregar_dades, dades_disponibles
from ..models.deriva import estat_deriva

PATRO_EDIFICI = re.compile(r"^ED-\d{3}$")
GRAVETATS = ("atencio", "critica")
CAMPS_EDIFICI = ["building_id", "site_id", "us_principal", "superficie_m2", "any_construccio", "pais", "completitud"]


class ErrorPeticio(ValueError):
    """Petició incorrecta (es tradueix a HTTP 400/422)."""


class NoTrobat(LookupError):
    """Recurs inexistent (es tradueix a HTTP 404)."""


class SenseDades(RuntimeError):
    """El pipeline encara no ha generat resultats (es tradueix a HTTP 503)."""


def _registres(df: pd.DataFrame) -> list[dict]:
    """DataFrame -> llista de diccionaris JSON (dates en ISO 8601 i sense NaN)."""
    out = df.copy()
    for col in out.columns:
        if pd.api.types.is_datetime64_any_dtype(out[col]):
            out[col] = out[col].dt.strftime("%Y-%m-%dT%H:%M:%S")
    out = out.astype(object).where(pd.notna(out), None)
    return out.to_dict(orient="records")


def _data(valor: str | None, nom: str) -> pd.Timestamp | None:
    if valor in (None, ""):
        return None
    try:
        return pd.Timestamp(valor)
    except (ValueError, TypeError) as exc:
        raise ErrorPeticio(f"El paràmetre '{nom}' no és una data vàlida (format AAAA-MM-DD)") from exc


@dataclass
class Servei:
    cfg: Config
    _dades: DadesTauler | None = None

    # ------------------------------------------------------------- utilitats
    def dades(self) -> DadesTauler:
        """Carrega les sortides del pipeline la primera vegada i les reutilitza."""
        if self._dades is None:
            if not dades_disponibles(self.cfg):
                raise SenseDades("Encara no hi ha resultats: executeu el pipeline")
            self._dades = carregar_dades(self.cfg)
        return self._dades

    def recarregar(self) -> None:
        self._dades = None

    def _validar_edifici(self, building_id: str) -> None:
        if not PATRO_EDIFICI.match(building_id or ""):
            raise ErrorPeticio("Identificador d'edifici no vàlid (format esperat: ED-001)")
        if building_id not in set(self.dades().buildings["building_id"]):
            raise NoTrobat(f"No existeix l'edifici {building_id}")

    # ------------------------------------------------------------- punts d'accés
    def salut(self) -> dict:
        disponibles = dades_disponibles(self.cfg)
        return {
            "estat": "ok" if disponibles else "sense_dades",
            "versio": str(self.cfg.get("versio")),
            "dades_disponibles": disponibles,
        }

    def edificis(self) -> list[dict]:
        b = self.dades().buildings
        return _registres(b[[c for c in CAMPS_EDIFICI if c in b.columns]])

    def prediccions(self, building_id: str, inici: str | None = None, fi: str | None = None,
                    model: str | None = None) -> dict:
        self._validar_edifici(building_id)
        d = self.dades()
        model = model or d.model_seleccionat
        if model not in set(d.prediccions["model"]):
            raise ErrorPeticio(f"Model desconegut: {model}")
        t0, t1 = _data(inici, "inici"), _data(fi, "fi")
        if t0 is not None and t1 is not None and t1 < t0:
            raise ErrorPeticio("La data 'fi' ha de ser posterior a 'inici'")
        p = d.prediccions
        m = (p["building_id"] == building_id) & (p["model"] == model) & (p["conjunt"] == "prova")
        if t0 is not None:
            m &= p["timestamp"] >= t0
        if t1 is not None:
            m &= p["timestamp"] < t1 + pd.Timedelta(days=1)
        serie = p.loc[m, ["timestamp", "real", "prediccio", "residu"]].sort_values("timestamp")
        serie[["real", "prediccio", "residu"]] = serie[["real", "prediccio", "residu"]].round(3)
        limit = int(self.cfg.get("api", {}).get("max_files_resposta", 5000))
        retallat = len(serie) > limit
        return {
            "building_id": building_id,
            "model": model,
            "files": min(len(serie), limit),
            "retallat": retallat,
            "dades": _registres(serie.head(limit)),
        }

    def alertes(self, building_id: str, gravetat: str | None = None) -> dict:
        self._validar_edifici(building_id)
        if gravetat and gravetat not in GRAVETATS:
            raise ErrorPeticio("Gravetat no vàlida: feu servir 'atencio' o 'critica'")
        a = carregar_alertes(self.cfg.ruta("sqlite"), building_id)
        if gravetat:
            a = a[a["gravetat"] == gravetat]
        camps = ["inici", "fi", "hores", "gravetat", "signe", "desviacio_max_sigma", "exces_kwh", "model", "estat"]
        return {"building_id": building_id, "total": len(a), "alertes": _registres(a[[c for c in camps if c in a.columns]])}

    def resum_models(self) -> dict:
        d = self.dades()
        resum = d.resum_prova.rename(columns={d.resum_prova.columns[0]: "model"}) if "model" not in d.resum_prova.columns else d.resum_prova
        deriva = estat_deriva(d.prediccions, d.metriques, d.model_seleccionat, self.cfg.get("deriva", {}))
        return {
            "model_seleccionat": d.model_seleccionat,
            "conjunt": "prova",
            "models": _registres(resum),
            "edificis_a_reentrenar": deriva.loc[deriva["cal_reentrenar"], "building_id"].tolist() if len(deriva) else [],
        }
