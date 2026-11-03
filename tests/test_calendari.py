"""Calendari per país, alineació de files i codificació cíclica."""

from datetime import date

import numpy as np
import pandas as pd
import pytest

from enersight.variables.calendari import festius_pais, variables_calendari


@pytest.mark.parametrize("pais", ["US", "GB", "IE"])
def test_nadal_2016_es_festiu(pais):
    resultat = variables_calendari(pd.Series(pd.to_datetime(["2016-12-25 10:00"])), pais)
    assert resultat.loc[0, "festiu"] == 1
    assert resultat.loc[0, "laborable"] == 0


def test_dies_festius_observats_i_cap_de_setmana():
    ts = pd.Series(pd.to_datetime([
        "2016-12-25 10:00", "2016-12-26 10:00", "2016-12-27 10:00", "2016-12-31 10:00",
    ]))
    resultat = variables_calendari(ts, "US")
    assert resultat["festiu"].tolist() == [1, 1, 0, 0]
    assert resultat["cap_setmana"].tolist() == [1, 0, 0, 1]
    assert resultat["laborable"].tolist() == [0, 0, 1, 0]


def test_pais_per_fila_i_index_original():
    ts = pd.Series(pd.to_datetime(["2017-07-04 12:00"] * 2), index=[40, 10])
    paisos = pd.Series(["us", " GB "], index=[0, 1])
    resultat = variables_calendari(ts, paisos)
    assert resultat.index.tolist() == [40, 10]
    assert resultat["festiu"].tolist() == [1, 0]
    assert resultat["laborable"].tolist() == [0, 1]


def test_cicliques_i_any_de_traspas():
    ts = pd.Series(pd.to_datetime(["2016-02-29 23:00", "2017-01-01 00:00"]))
    resultat = variables_calendari(ts, "US")
    assert resultat["dia_any"].tolist() == [60, 1]
    assert resultat.loc[0, "doy_sin"] == pytest.approx(np.sin(2 * np.pi * 59 / 366))
    assert resultat.loc[1, "doy_sin"] == pytest.approx(0)
    for nom in ["hora", "dow", "doy"]:
        assert np.allclose(resultat[f"{nom}_sin"] ** 2 + resultat[f"{nom}_cos"] ** 2, 1)


def test_substitucio_de_cap_d_any_anterior():
    assert date(2021, 12, 31) in festius_pais("US", [2021])


@pytest.mark.parametrize("pais", ["XX", "", None])
def test_rebutja_pais_incorrecte(pais):
    with pytest.raises(ValueError):
        festius_pais(pais, [2016])


def test_rebutja_dates_absents_i_longituds_diferents():
    with pytest.raises(ValueError, match="temporals absents"):
        variables_calendari(pd.Series([pd.NaT]), "US")
    with pytest.raises(ValueError, match="longitud"):
        variables_calendari(pd.Series(pd.to_datetime(["2016-12-25"])), pd.Series(["US", "GB"]))


def test_serie_buida():
    resultat = variables_calendari(pd.Series([], dtype="datetime64[ns]"), "US")
    assert resultat.empty
    assert "laborable" in resultat.columns
