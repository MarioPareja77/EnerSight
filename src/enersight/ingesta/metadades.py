"""
EnerSight · M1 — Integració de metadades d'edificis i pseudonimització
======================================================================
Responsable: Mario Pareja Nieto (tasca 3.1.2 · requisits RF01 i RNF05)

* Normalitza les metadades de BDG2 a l'esquema 'buildings' (Taula 15 de la memòria).
* Substitueix l'identificador original (p. ex. "Panther_office_Hannah", que conté
  un nom de persona) per un codi neutre (ED-001, ED-002...). La correspondència es
  guarda a la taula 'map_ids', que no surt mai del servidor i no es mostra al tauler.
* Dedueix el país de cada lloc a partir de la zona horària, perquè el mòdul de
  calendari (Arnau) pugui aplicar els festius correctes.
"""

from __future__ import annotations

import logging

import pandas as pd

log = logging.getLogger(__name__)

PAIS_PER_ZONA = {
    "US/Eastern": "US", "US/Central": "US", "US/Mountain": "US", "US/Pacific": "US",
    "Europe/London": "GB", "Europe/Dublin": "IE",
}


def pseudonimitzar(ids_originals: list[str], prefix: str = "ED") -> pd.DataFrame:
    """Crea la taula de correspondència id_original -> building_id codificat."""
    ordenats = sorted(ids_originals)
    return pd.DataFrame({
        "building_id": [f"{prefix}-{i:03d}" for i in range(1, len(ordenats) + 1)],
        "id_original": ordenats,
    })


def normalitzar_metadades(meta: pd.DataFrame, mapa: pd.DataFrame) -> pd.DataFrame:
    """Converteix les metadades de BDG2 a l'esquema 'buildings'."""
    m = meta.merge(mapa, left_on="building_id", right_on="id_original", suffixes=("_orig", ""))
    buildings = pd.DataFrame({
        "building_id": m["building_id"],
        "site_id": m["site_id"],
        "us_principal": m["primaryspaceusage"],
        "superficie_m2": pd.to_numeric(m.get("sqm"), errors="coerce"),
        "any_construccio": pd.to_numeric(m.get("yearbuilt"), errors="coerce"),
        "lat": m["lat"],
        "lng": m["lng"],
        "timezone": m["timezone"],
        "pais": m["timezone"].map(PAIS_PER_ZONA).fillna("US"),
        "completitud": m.get("completitud"),
    })
    # Les metadades incompletes (superfície o any) s'imputen amb la mediana del lloc
    # i es deixa constància al log (risc identificat a la tasca 3.1.2).
    for col in ("superficie_m2", "any_construccio"):
        buits = buildings[col].isna().sum()
        if buits:
            buildings[col] = buildings.groupby("site_id")[col].transform(lambda s: s.fillna(s.median()))
            buildings[col] = buildings[col].fillna(buildings[col].median())
            log.warning("Metadades: %d valors buits a '%s' imputats amb la mediana del lloc", buits, col)
    return buildings.sort_values("building_id").reset_index(drop=True)


def aplicar_mapa(lectures: pd.DataFrame, mapa: pd.DataFrame) -> pd.DataFrame:
    """Substitueix els identificadors originals de les lectures pels codificats."""
    dic = dict(zip(mapa["id_original"], mapa["building_id"]))
    out = lectures.copy()
    out["building_id"] = out["building_id"].map(dic)
    if out["building_id"].isna().any():
        raise ValueError("Hi ha lectures d'edificis que no són a la taula de correspondència")
    return out
