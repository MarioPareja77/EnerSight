"""
EnerSight · M1 — Neteja de les sèries de consum
===============================================
Responsable: Mario Pareja Nieto (tasca 3.1.3 · requisits RF03 i RF13)

Regles de neteja (documentades a la memòria, apartat 3.8), per edifici:

  R1. Valors negatius                         -> buit (NaN)
  R2. Zeros sostinguts ≥ N hores seguides     -> buit (comptador aturat)
  R3. Pics aïllats (z robust > llindar)       -> buit                      (INC-04)
  R4. Buits curts sencers (≤ M hores)         -> interpolació lineal       (INC-07)
  R5. Buits llargs                            -> es mantenen com a NaN i es marquen

INC-04: R3 només elimina pics aïllats (tirades de com a màxim `pic_max_hores`
hores seguides). Un canvi de consum que dura més hores no és un error de lectura:
és justament el que ha de detectar el mòdul d'alertes, i no s'ha d'esborrar.

INC-07: R4 només interpola un buit si és curt SENCER. Abans, amb
`interpolate(limit=M)`, pandas omplia les M primeres hores dels buits llargs
i hi inventava dades; ara un buit llarg es queda tot com a NaN (R5).

Cada registre rep una marca de qualitat: 'ok', 'interpolat' o 'descartat'.
A més, es genera un informe amb el nombre de correccions de cada regla i edifici,
que és l'evidència de l'indicador "completitud ≥ 90 %" (Taula 23).
"""

from __future__ import annotations

import logging

import numpy as np
import pandas as pd

log = logging.getLogger(__name__)

PIC_MAX_HORES = 2   # INC-04: tirada màxima d'hores extremes que es considera un pic aïllat


def _longitud_tirades(mascara: pd.Series) -> pd.Series:
    """Per a cada posició, longitud de la tirada de True consecutius a què pertany."""
    grups = (mascara != mascara.shift()).cumsum()
    return mascara.groupby(grups).transform("size").where(mascara, 0)


def z_robust(valors: pd.Series) -> pd.Series:
    """z robust = 0,6745·(x − mediana) / MAD. Poc sensible als propis outliers."""
    mediana = valors.median()
    mad = (valors - mediana).abs().median()
    if not mad or np.isnan(mad):
        return pd.Series(0.0, index=valors.index)
    return 0.6745 * (valors - mediana) / mad


def netejar_edifici(serie: pd.DataFrame, zeros_max: int, z_max: float, interp_max: int,
                    pic_max: int = PIC_MAX_HORES) -> tuple[pd.DataFrame, dict]:
    """Neteja la sèrie d'un sol edifici (columnes timestamp, consum_kwh)."""
    s = serie.set_index("timestamp")["consum_kwh"].astype(float)
    # Reindexem a freqüència horària completa per fer visibles els buits.
    s = s.reindex(pd.date_range(s.index.min(), s.index.max(), freq="h"))
    informe = {"files": len(s), "buits_inicials": int(s.isna().sum())}

    negatius = s < 0
    s[negatius] = np.nan
    informe["R1_negatius"] = int(negatius.sum())

    zeros = _longitud_tirades((s == 0).fillna(False)) >= zeros_max
    s[zeros] = np.nan
    informe["R2_zeros_sostinguts"] = int(zeros.sum())

    # El z robust es calcula per hora del dia: un consum alt a les 12 h no és anòmal.
    z = s.groupby(s.index.hour).transform(z_robust)
    candidats = (z.abs() > z_max).fillna(False)
    # INC-04: només els pics aïllats; les tirades llargues són canvis reals de consum.
    extrems = candidats & (_longitud_tirades(candidats) <= pic_max)
    s[extrems] = np.nan
    informe["R3_extrems"] = int(extrems.sum())
    informe["R3_tirades_conservades"] = int((candidats & ~extrems).sum())

    # INC-07: només s'interpolen els buits interiors que són curts sencers.
    buits = s.isna()
    curts = buits & (_longitud_tirades(buits) <= interp_max)
    s_interp = s.interpolate(method="linear", limit_area="inside").where(~buits | curts)
    interpolats = buits & s_interp.notna()
    informe["R4_interpolats"] = int(interpolats.sum())
    informe["R5_buits_finals"] = int(s_interp.isna().sum())
    informe["completitud_final"] = round(1 - informe["R5_buits_finals"] / max(len(s), 1), 4)

    qualitat = np.where(s_interp.isna(), "descartat", np.where(interpolats, "interpolat", "ok"))
    net = pd.DataFrame({"timestamp": s.index, "consum_kwh": s_interp.to_numpy(), "qualitat": qualitat})
    return net, informe


def netejar_lectures(lectures: pd.DataFrame, cfg_neteja: dict) -> tuple[pd.DataFrame, pd.DataFrame]:
    """Aplica la neteja a tots els edificis. Retorna (lectures_netes, informe)."""
    parts, informes = [], []
    for edifici, grup in lectures.groupby("building_id", sort=True):
        net, inf = netejar_edifici(
            grup[["timestamp", "consum_kwh"]],
            cfg_neteja["zeros_consecutius_max"],
            cfg_neteja["z_robust_max"],
            cfg_neteja["interpolacio_max_hores"],
            cfg_neteja.get("pic_max_hores", PIC_MAX_HORES),
        )
        net.insert(0, "building_id", edifici)
        parts.append(net)
        informes.append({"building_id": edifici, **inf})
    netes = pd.concat(parts, ignore_index=True)
    informe = pd.DataFrame(informes)
    valids = (netes["qualitat"] != "descartat").mean()
    log.info("Neteja: %d files, %.1f %% de registres vàlids", len(netes), 100 * valids)
    return netes, informe
