"""
Proves del seguiment de la deriva del model (MAPE mòbil).
Responsable: Ian Flores Fernández (TEA4)

Execució:  pytest tests/test_deriva.py -q
"""

import numpy as np
import pandas as pd
import pytest

from enersight.models.deriva import estat_deriva, llindar_reentrenament, mape_diari, mape_mobil


def _pred(errors_relatius, edifici="ED-001", model="ridge", inici="2017-10-01"):
    """Una sèrie horària de N dies amb un error relatiu fix per dia (real = 100)."""
    files = []
    for d, e in enumerate(errors_relatius):
        for h in range(24):
            files.append({
                "building_id": edifici, "model": model, "conjunt": "prova",
                "timestamp": pd.Timestamp(inici) + pd.Timedelta(days=d, hours=h),
                "real": 100.0, "prediccio": 100.0 * (1 + e),
            })
    return pd.DataFrame(files)


def _metriques(mape_val, edifici="ED-001", model="ridge"):
    return pd.DataFrame({"building_id": [edifici], "model": [model], "conjunt": ["validacio"], "mape": [mape_val]})


def test_mape_diari_es_correcte():
    diari = mape_diari(_pred([0.10, 0.20]))
    assert diari["mape"].round(6).tolist() == [10.0, 20.0]


def test_mape_mobil_respecta_min_dies():
    mobil = mape_mobil(_pred([0.1] * 10), finestra_dies=30, min_dies=7)
    assert mobil["mape_mobil"].iloc[:6].isna().all()
    assert mobil["mape_mobil"].iloc[6] == pytest.approx(10.0)


def test_llindar_usa_el_maxim_entre_absolut_i_relatiu():
    assert llindar_reentrenament(5.0) == 20.0          # 1,5·5 = 7,5 < 20
    assert llindar_reentrenament(20.0) == 30.0         # 1,5·20 = 30 > 20
    assert llindar_reentrenament(np.nan) == 20.0       # sense referència: llindar absolut


def test_model_estable_no_demana_reentrenament():
    estat = estat_deriva(_pred([0.10] * 40), _metriques(10.0), "ridge")
    assert not bool(estat.loc[0, "cal_reentrenar"])


def test_model_que_empitjora_demana_reentrenament():
    # 20 dies bons (10 %) i 20 dolents (50 %): els últims 30 dies tenen 10 bons i 20 dolents,
    # de manera que el MAPE mòbil final és (10·10 + 20·50) / 30 ≈ 36,7 % > 20 %.
    estat = estat_deriva(_pred([0.10] * 20 + [0.50] * 20), _metriques(10.0), "ridge")
    assert bool(estat.loc[0, "cal_reentrenar"])
    assert estat.loc[0, "mape_mobil_actual"] == pytest.approx(110 / 3)


def test_sense_prediccions_retorna_taula_buida():
    buida = _pred([])
    assert estat_deriva(buida.reindex(columns=["building_id", "model", "conjunt", "timestamp", "real", "prediccio"]),
                        _metriques(10.0), "ridge").empty
