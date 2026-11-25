"""
Proves de la detecció d'alertes (M5) i dels indicadors del tauler (M6).
Responsable: Ainoa Piudo Cabello (tasca 3.4.2 i 3.4.1)

Es fa servir σ = 1 perquè el residu coincideixi amb la desviació en unitats de σ:
un residu de 3,5 vol dir «3,5σ».

Execució:  pytest tests/test_alertes.py -q
"""

import numpy as np
import pandas as pd
import pytest

from enersight.alertes.deteccio import detectar_alertes, estimar_sigma
from enersight.dashboard.dades import indicadors

SIGMA = pd.DataFrame({"building_id": ["ED-001"], "laborable": [True], "sigma": [1.0]})


def _prediccions(residus, inici="2017-10-02 00:00"):
    """Sèrie horària d'un edifici amb els residus indicats (predicció constant de 100 kWh)."""
    residus = np.asarray(residus, dtype=float)
    return pd.DataFrame({
        "building_id": "ED-001",
        "timestamp": pd.date_range(inici, periods=len(residus), freq="h"),
        "real": 100.0 + residus,
        "prediccio": 100.0,
        "residu": residus,
        "laborable": True,
    })


def test_sigma_es_calcula_per_edifici_i_tipus_de_dia():
    validacio = pd.DataFrame({
        "building_id": "ED-001",
        "laborable": [True] * 4 + [False] * 4,
        "residu": [1, -1, 1, -1, 10, -10, 10, -10],
    })
    sigma = estimar_sigma(validacio).set_index("laborable")["sigma"]
    assert sigma[True] == pytest.approx(pd.Series([1, -1, 1, -1]).std())
    assert sigma[False] == pytest.approx(pd.Series([10, -10, 10, -10]).std())
    assert sigma[False] > sigma[True]


def test_sense_alertes_si_el_residu_es_normal():
    alertes = detectar_alertes(_prediccions([0.5, -0.5] * 12), SIGMA)
    assert alertes.empty


def test_alerta_d_atencio_nomes_si_dura_el_minim_d_hores():
    llarga = detectar_alertes(_prediccions([0] * 5 + [3.5] * 4 + [0] * 5), SIGMA)
    assert len(llarga) == 1
    assert llarga.loc[0, "gravetat"] == "atencio"
    assert llarga.loc[0, "hores"] == 4
    assert llarga.loc[0, "signe"] == "exces"

    curta = detectar_alertes(_prediccions([0] * 5 + [3.5] * 2 + [0] * 5), SIGMA)
    assert curta.empty


def test_alerta_critica_si_supera_4_sigma_durant_6_hores():
    alertes = detectar_alertes(_prediccions([0] * 5 + [4.5] * 7 + [0] * 5), SIGMA)
    assert len(alertes) == 1
    assert alertes.loc[0, "gravetat"] == "critica"
    assert alertes.loc[0, "hores"] == 7


def test_consum_per_sota_de_la_predicio_es_alerta_de_defecte():
    alertes = detectar_alertes(_prediccions([0] * 5 + [-3.5] * 4 + [0] * 5), SIGMA)
    assert len(alertes) == 1
    assert alertes.loc[0, "signe"] == "defecte"
    assert alertes.loc[0, "exces_kwh"] < 0


def test_un_buit_de_dades_talla_l_episodi():
    primera = _prediccions([3.5] * 3, inici="2017-10-02 00:00")
    segona = _prediccions([3.5] * 3, inici="2017-10-02 06:00")   # falten les hores 03:00–05:00
    alertes = detectar_alertes(pd.concat([primera, segona], ignore_index=True), SIGMA)
    assert len(alertes) == 2
    assert (alertes["hores"] == 3).all()


def test_baixar_el_llindar_dona_mes_alertes():
    serie = _prediccions([0] * 5 + [2.5] * 4 + [0] * 5)
    assert len(detectar_alertes(serie, SIGMA, k_atencio=3.0)) == 0
    assert len(detectar_alertes(serie, SIGMA, k_atencio=2.0)) == 1


def test_indicadors_del_tauler():
    serie = pd.DataFrame({"real": [10.0, 20.0, 30.0], "prediccio": [8.0, 16.0, 24.0]})
    alertes = pd.DataFrame({"gravetat": ["atencio", "critica", "critica"]})
    kpi = indicadors(serie, alertes)
    assert kpi["consum_real_kwh"] == 60
    assert kpi["consum_predit_kwh"] == 48
    assert kpi["desviacio_pct"] == pytest.approx(25.0)
    assert kpi["alertes_atencio"] == 1
    assert kpi["alertes_critiques"] == 2