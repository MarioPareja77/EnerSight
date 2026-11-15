"""Meteorologia horària: NASA POWER amb cache i alternativa BDG2 (RF02).

Adaptat del prototip del grup generat amb assistència d'IA.
La integració amb els comptadors de BDG2 es validarà separadament.
"""

from __future__ import annotations

import hashlib
import json
import logging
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
LATITUD_PER_DEFECTE = 40.0
# Llindars operatius del prototip; no són límits físics universals.
RANGS_FISICS = {"temperatura": (-50, 60), "humitat": (0, 100), "radiacio": (0, 1400), "precipitacio": (0, 300)}
log = logging.getLogger(__name__)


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


def humitat_relativa(
    temp: pd.Series | float, rosada: pd.Series | float,
) -> pd.Series | np.float64:
    """Estima la humitat relativa (%) amb la fórmula de Magnus, en graus C."""
    a, b = 17.625, 243.04
    hr = 100 * np.exp(a * rosada / (b + rosada) - a * temp / (b + temp))
    return np.clip(hr, 0, 100)


def elevacio_solar(timestamp: pd.Series, lat: float) -> np.ndarray:
    """Elevació solar aproximada; tracta l'hora rebuda com a hora solar.

    No corregeix la longitud, l'equació del temps ni l'horari d'estiu.
    Aquesta simplificació s'ha de considerar en avaluar les variables.
    """
    dia = timestamp.dt.dayofyear.to_numpy()
    hora = timestamp.dt.hour.to_numpy() + 0.5
    declinacio = np.radians(23.44) * np.sin(2 * np.pi * (284 + dia) / 365)
    angle_horari = np.radians(15 * (hora - 12))
    phi = np.radians(lat)
    sin_e = (
        np.sin(phi) * np.sin(declinacio)
        + np.cos(phi) * np.cos(declinacio) * np.cos(angle_horari)
    )
    return np.degrees(np.arcsin(np.clip(sin_e, -1, 1)))


def radiacio_estimada(
    timestamp: pd.Series, lat: float, nuvolositat: pd.Series,
) -> np.ndarray:
    """Aproximació de radiació (W/m²), no una mesura observada.

    Conserva el model de cel clar del prototip del grup (990*sin(e)-30)
    amb correcció per núvols en octes. Si falta la nuvolositat, assumeix 4/8.
    És una estimació simplificada pendent de calibratge.
    """
    elev = np.clip(elevacio_solar(timestamp, lat), 0, None)
    cel_clar = np.clip(990 * np.sin(np.radians(elev)) - 30, 0, None)
    if nuvolositat.isna().any():
        log.warning("Nuvolositat absent: s'assumeix 4/8 per estimar la radiació")
    nuvols = nuvolositat.fillna(4).clip(0, 8).to_numpy()
    return cel_clar * (1 - 0.75 * (nuvols / 8) ** 3.4)


def meteo_des_de_bdg2(
    meteo_bdg2: pd.DataFrame, coords: dict[str, float],
) -> pd.DataFrame:
    """Normalitza weather.csv; coords relaciona cada site_id amb la latitud.

    Si manca la latitud s'usa 40 graus i es marca la font com a estimada.
    La humitat i la radiació són estimades. Els -1 de precipitació es tracten
    com a traces (0 mm); els valors absents es mantenen com a NaN.
    """
    parts = []
    for site, grup in meteo_bdg2.groupby("site_id"):
        lat = coords.get(site)
        latitud_estimada = lat is None or pd.isna(lat) or not np.isfinite(lat) or not -90 <= lat <= 90
        if latitud_estimada:
            lat = LATITUD_PER_DEFECTE
            log.warning("Lloc %s sense latitud vàlida: radiació estimada amb %.1f graus", site, lat)
        g = grup.copy()
        g["timestamp"] = pd.to_datetime(g["timestamp"])
        g = g.sort_values("timestamp")
        g["temperatura"] = g["airTemperature"]
        g["humitat"] = humitat_relativa(g["airTemperature"], g["dewTemperature"])
        g["radiacio"] = radiacio_estimada(g["timestamp"], lat, g["cloudCoverage"])
        g["precipitacio"] = g["precipDepth1HR"].replace(-1, 0)
        g["font"] = "bdg2_latitud_estimada" if latitud_estimada else "bdg2"
        parts.append(g[COLUMNES])
    return pd.concat(parts, ignore_index=True) if parts else pd.DataFrame(columns=COLUMNES)


def eliminar_valors_impossibles(meteo: pd.DataFrame) -> pd.DataFrame:
    """Substitueix per NaN valors no numèrics, infinits o fora del rang operatiu."""
    resultat = meteo.copy()
    for columna, (minim, maxim) in RANGS_FISICS.items():
        numerica = pd.to_numeric(resultat[columna], errors="coerce")
        invalids = resultat[columna].notna() & (
            numerica.isna() | ~np.isfinite(numerica) | ~numerica.between(minim, maxim)
        )
        if invalids.any():
            log.warning("Meteo: %d valors invàlids de %s es converteixen a NaN", int(invalids.sum()), columna)
        resultat[columna] = numerica.mask(invalids)
    return resultat


def completar_buits(meteo: pd.DataFrame, max_interp: int = 6) -> pd.DataFrame:
    """Regularitza cada lloc a hores i interpola només buits interiors curts.

    Els buits sencers de més de max_interp hores i els dels extrems queden
    absents. No s'arrosseguen valors de manera indefinida ni entre llocs.
    Excepció explícita: si tota la precipitació d'un lloc és absent, s'assumeix
    0 mm, s'emet un avís i es marca font amb 'precipitacio_assumida'.
    """
    if max_interp < 0:
        raise ValueError("max_interp no pot ser negatiu")
    meteo = eliminar_valors_impossibles(meteo)
    parts = []
    for site, grup in meteo.groupby("site_id"):
        g = grup.copy()
        g["timestamp"] = pd.to_datetime(g["timestamp"])
        g = g.drop_duplicates("timestamp").set_index("timestamp").sort_index()
        idx = pd.date_range(g.index.min(), g.index.max(), freq="h")
        g = g.reindex(idx)
        for columna in ["temperatura", "humitat", "radiacio", "precipitacio"]:
            buits = g[columna].isna()
            tirades = buits.ne(buits.shift()).cumsum()
            longitud = buits.groupby(tirades).transform("sum")
            interpolada = g[columna].interpolate(method="time", limit_area="inside")
            omplir = buits & (longitud <= max_interp)
            g.loc[omplir, columna] = interpolada.loc[omplir]
        g["site_id"] = site
        # No s'atribueix a NASA un punt interpolat entre fonts diferents.
        font_abans = g["font"].ffill()
        font_despres = g["font"].bfill()
        mateixa_font = font_abans.eq(font_despres)
        g["font"] = g["font"].fillna(font_abans.where(mateixa_font))
        if g["precipitacio"].isna().all():
            log.warning("Lloc %s sense precipitació disponible: s'assumeix 0 mm, no és una observació", site)
            g["precipitacio"] = 0.0
            g["font"] = g["font"].fillna("desconeguda").astype(str) + "|precipitacio_assumida"
        parts.append(g.rename_axis("timestamp").reset_index())
    return pd.concat(parts, ignore_index=True)[COLUMNES] if parts else pd.DataFrame(columns=COLUMNES)


def obtenir_meteo(
    buildings: pd.DataFrame,
    meteo_bdg2: pd.DataFrame | None,
    cfg_meteo: dict,
    dir_cache: Path,
) -> pd.DataFrame:
    """Consulta NASA per lloc, amb alternativa BDG2 si hi ha errors d'accés.

    font='bdg2' permet treballar directament amb el fitxer local. Calen
    les columnes site_id, lat i lng a buildings. No descarrega weather.csv.
    """
    font = cfg_meteo.get("font", "nasa_power")
    if font not in {"nasa_power", "bdg2"}:
        raise ValueError(f"Font meteorològica desconeguda: {font}")
    llocs = buildings.groupby("site_id")[["lat", "lng"]].first()
    parts = []
    for site, fila in llocs.iterrows():
        coordenades_valides = (
            pd.notna(fila["lat"]) and pd.notna(fila["lng"])
            and np.isfinite(fila["lat"]) and np.isfinite(fila["lng"])
            and -90 <= fila["lat"] <= 90 and -180 <= fila["lng"] <= 180
        )
        if font == "nasa_power" and not coordenades_valides:
            log.warning("Lloc %s sense coordenades vàlides: no es consulta NASA, s'intenta BDG2", site)
        if font == "nasa_power" and coordenades_valides:
            try:
                dades = descarregar_nasa_power(
                    site, fila["lat"], fila["lng"], cfg_meteo, dir_cache,
                )
                if dades.empty:
                    raise ValueError("NASA no ha retornat registres")
                parts.append(dades)
                continue
            except (requests.RequestException, ValueError, KeyError, OSError) as exc:
                log.warning("NASA no disponible per a %s (%s); s'intenta BDG2", site, exc)
        if meteo_bdg2 is None:
            raise RuntimeError(f"No hi ha alternativa meteorològica BDG2 per al lloc {site}")
        alternativa = meteo_bdg2.loc[meteo_bdg2["site_id"] == site]
        if alternativa.empty:
            raise RuntimeError(f"weather.csv no conté dades del lloc {site}")
        parts.append(meteo_des_de_bdg2(alternativa, {site: fila["lat"]}))
    if not parts:
        return pd.DataFrame(columns=COLUMNES)
    return completar_buits(pd.concat(parts, ignore_index=True))
