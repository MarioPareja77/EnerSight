"""Variables temporals i festius per país (tasca 3.2.3, RF04).

Adaptat del prototip del grup. Les dates han d'estar en l'hora local del lloc;
el mòdul no dedueix el país ni converteix zones horàries.
"""

from __future__ import annotations

from datetime import date

import holidays
import numpy as np
import pandas as pd


def festius_pais(pais: str, anys: list[int]) -> set[date]:
    """Festius públics del país, incloent dies de substitució (observed).

    Inclou anys adjacents per recollir substitucions que creuen l'any.
    No aplica calendaris autonòmics, escolars o propis de cada edifici.
    Un país desconegut dona error; no es canvia silenciosament a US.
    """
    if not isinstance(pais, str) or not pais.strip():
        raise ValueError("Cal indicar un codi de país")
    pais = pais.strip().upper()
    anys = sorted(set(int(any_) for any_ in anys))
    ampliats = sorted({a + delta for a in anys for delta in (-1, 0, 1)})
    try:
        calendari = holidays.country_holidays(pais, years=ampliats, observed=True)
    except (NotImplementedError, KeyError) as exc:
        raise ValueError(f"País no admès pel calendari: {pais}") from exc
    return {dia for dia in calendari if dia.year in anys}


def _cicliques(valors, periode, nom: str) -> dict[str, np.ndarray]:
    angle = 2 * np.pi * np.asarray(valors) / np.asarray(periode)
    return {f"{nom}_sin": np.sin(angle), f"{nom}_cos": np.cos(angle)}


def variables_calendari(timestamp: pd.Series, pais: pd.Series | str) -> pd.DataFrame:
    """Genera calendari i variables cícliques conservant l'ordre i l'índex.

    pais pot ser un codi per a totes les files o una sèrie de la mateixa
    longitud, aparellada per posició. Rebutja dates i països absents.
    laborable=1 significa dilluns-divendres no festiu, no ocupació real.
    """
    ts = pd.to_datetime(timestamp, errors="raise")
    if ts.isna().any():
        raise ValueError("Hi ha marques temporals absents")
    if isinstance(pais, str):
        paisos = pd.Series(pais, index=ts.index)
    else:
        if len(pais) != len(ts):
            raise ValueError("La sèrie de països ha de tenir la mateixa longitud que les dates")
        paisos = pd.Series(pais.to_numpy(), index=ts.index)
    if paisos.isna().any() or not paisos.map(lambda p: isinstance(p, str) and bool(p.strip())).all():
        raise ValueError("Hi ha països absents o codis no vàlids")
    paisos = paisos.str.strip().str.upper()
    festiu = np.zeros(len(ts), dtype=bool)
    for p in paisos.unique():
        mascara = paisos.eq(p).to_numpy()
        dates_pais = ts.iloc[np.flatnonzero(mascara)]
        anys = sorted(dates_pais.dt.year.unique().tolist())
        festiu[mascara] = dates_pais.dt.date.isin(festius_pais(p, anys)).to_numpy()

    df = pd.DataFrame({
        "hora": ts.dt.hour,
        "dia_setmana": ts.dt.dayofweek,
        "cap_setmana": (ts.dt.dayofweek >= 5).astype(int),
        "festiu": festiu.astype(int),
        "mes": ts.dt.month,
        "dia_any": ts.dt.dayofyear,
    }, index=ts.index)
    df["laborable"] = ((df["cap_setmana"] == 0) & (df["festiu"] == 0)).astype(int)
    # El primer dia de l'any té fase zero; els anys de traspàs tenen 366 dies.
    dies_any = np.where(ts.dt.is_leap_year, 366, 365)
    for valors, periode, nom in (
        (df["hora"], 24, "hora"),
        (df["dia_setmana"], 7, "dow"),
        (df["dia_any"] - 1, dies_any, "doy"),
    ):
        for columna, valors_ciclics in _cicliques(valors, periode, nom).items():
            df[columna] = valors_ciclics
    return df
