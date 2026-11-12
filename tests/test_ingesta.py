"""Proves de M1 · neteja de les sèries de consum (tasca 3.1.3, INC-04 i INC-07).

Fan servir una sèrie sintètica de 30 dies, sense descarregar BDG2.
"""

import numpy as np
import pandas as pd
import pytest

from enersight.ingesta.neteja import netejar_edifici, netejar_lectures

CFG = {"zeros_consecutius_max": 24, "z_robust_max": 6.0, "interpolacio_max_hores": 3}


@pytest.fixture
def serie():
    """30 dies horaris amb perfil diari i una mica de soroll (llavor fixa)."""
    rng = np.random.default_rng(42)
    ts = pd.date_range("2016-03-01", periods=30 * 24, freq="h")
    consum = 100 + 20 * np.sin(2 * np.pi * ts.hour / 24) + rng.normal(0, 1, len(ts))
    return pd.DataFrame({"timestamp": ts, "consum_kwh": consum})


def netejar(df):
    return netejar_edifici(df, CFG["zeros_consecutius_max"], CFG["z_robust_max"],
                           CFG["interpolacio_max_hores"])


def test_r1_negatius_es_buiden_i_s_interpolen(serie):
    serie.loc[100, "consum_kwh"] = -5.0
    net, inf = netejar(serie)
    assert inf["R1_negatius"] == 1
    assert net.loc[100, "qualitat"] == "interpolat"
    assert net.loc[100, "consum_kwh"] > 0


def test_r2_zeros_sostinguts(serie):
    serie.loc[200:223, "consum_kwh"] = 0.0          # 24 h seguides a zero
    net, inf = netejar(serie)
    assert inf["R2_zeros_sostinguts"] == 24
    assert (net.loc[200:223, "qualitat"] == "descartat").all()


def test_r3_elimina_pic_aillat(serie):
    serie.loc[300, "consum_kwh"] += 80               # pic d'una hora
    net, inf = netejar(serie)
    assert inf["R3_extrems"] == 1
    assert net.loc[300, "qualitat"] == "interpolat"


def test_r3_conserva_canvi_sostingut_inc04(serie):
    serie.loc[400:447, "consum_kwh"] += 80           # 48 h de consum alt (anomalia real)
    net, inf = netejar(serie)
    assert inf["R3_extrems"] == 0
    assert (net.loc[400:447, "qualitat"] == "ok").all()
    assert net.loc[400:447, "consum_kwh"].mean() > 150


def test_r4_interpola_buit_curt_sencer(serie):
    serie = serie.drop(index=range(500, 503))        # buit de 3 h
    net, inf = netejar(serie)
    assert inf["R4_interpolats"] == 3
    assert (net.loc[500:502, "qualitat"] == "interpolat").all()


def test_r5_buit_llarg_no_s_interpola_inc07(serie):
    serie = serie.drop(index=range(600, 605))        # buit de 5 h
    net, inf = netejar(serie)
    assert inf["R4_interpolats"] == 0
    assert inf["R5_buits_finals"] == 5
    assert (net.loc[600:604, "qualitat"] == "descartat").all()
    assert inf["completitud_final"] == round(1 - 5 / (30 * 24), 4)

    # I netejar_lectures ho aplica edifici per edifici i calcula l'informe.
    serie["building_id"] = "B01"
    netes, informe = netejar_lectures(serie, CFG)
    assert list(informe["building_id"]) == ["B01"]
    assert len(netes) == 30 * 24
