"""Client horari de NASA POWER amb memòria cau local (RF02).

Adaptat del prototip del grup generat amb assistència d'IA.
La integració amb els comptadors de BDG2 es validarà separadament.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

import numpy as np
import pandas as pd
import requests

COLUMNES = [
    "site_id", "timestamp", "temperatura", "humitat", "radiacio",
    "precipitacio", "font",
]
MAPA_NASA = {
    "T2M": "temperatura",
    "RH2M": "humitat",
    "ALLSKY_SFC_SW_DWN": "radiacio",
    "PRECTOTCORR": "precipitacio",
}
VALOR_BUIT_NASA = -999.0


def parsejar_resposta_nasa(dades: dict, site_id: str) -> pd.DataFrame:
    """Converteix les claus AAAAMMDDHH a dates i el sentinella -999 a NaN."""
    parametres = dades["properties"]["parameter"]
    df = pd.DataFrame(parametres)
    df.index = pd.to_datetime(df.index, format="%Y%m%d%H")
    df = df.replace(VALOR_BUIT_NASA, np.nan).rename(columns=MAPA_NASA)
    df = df.sort_index().rename_axis("timestamp").reset_index()
    df["site_id"] = site_id
    df["font"] = "nasa_power"
    for columna in COLUMNES:
        if columna not in df:
            df[columna] = np.nan
    return df[COLUMNES]


def descarregar_nasa_power(
    site_id: str,
    lat: float,
    lng: float,
    cfg_meteo: dict,
    dir_cache: Path,
    inici: str = "20160101",
    fi: str = "20171231",
) -> pd.DataFrame:
    """Descarrega dades horàries o reutilitza una resposta de la mateixa consulta.

    Les marques temporals conserven la referència LST de NASA: hora solar
    local, que pot diferir de l'hora oficial i no acredita l'alineació amb BDG2.
    Els errors HTTP es propaguen; no es desa una resposta amb un esquema invàlid.
    """
    params = {
        "parameters": ",".join(cfg_meteo["parametres"]),
        "community": cfg_meteo.get("comunitat", "RE"),
        "latitude": round(lat, 4),
        "longitude": round(lng, 4),
        "start": inici,
        "end": fi,
        "format": "JSON",
        "time-standard": "LST",
    }
    # La clau inclou tota la consulta: canviar coordenades o paràmetres no ha
    # de reutilitzar dades antigues d'un lloc amb el mateix identificador.
    consulta = json.dumps(
        {"url": cfg_meteo["url_api"], "params": params}, sort_keys=True,
    )
    clau = hashlib.sha256(consulta.encode("utf-8")).hexdigest()
    dir_cache = Path(dir_cache)
    dir_cache.mkdir(parents=True, exist_ok=True)
    fitxer = dir_cache / f"nasa_{clau}.json"

    if fitxer.exists():
        dades = json.loads(fitxer.read_text(encoding="utf-8"))
        return parsejar_resposta_nasa(dades, site_id)

    resposta = requests.get(
        cfg_meteo["url_api"], params=params,
        timeout=cfg_meteo.get("timeout_s", 60),
    )
    resposta.raise_for_status()
    dades = resposta.json()
    resultat = parsejar_resposta_nasa(dades, site_id)
    fitxer.write_text(json.dumps(dades), encoding="utf-8")
    return resultat
