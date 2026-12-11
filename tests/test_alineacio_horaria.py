"""Alineació horària entre meteorologia i consum (retorn del TEA3).

Comprova que cada lectura rep la meteorologia de la mateixa hora, sense
desplaçaments ni aproximacions a l'hora més propera, tant amb NASA POWER
com amb el weather.csv de BDG2.
"""

import numpy as np
import pandas as pd

from enersight.variables.features import construir_features
from enersight.variables.meteo import completar_buits, meteo_des_de_bdg2, parsejar_resposta_nasa

HORES = pd.date_range("2016-03-01 00:00", periods=48, freq="h")


def _edificis():
    return pd.DataFrame({
        "building_id": ["a"], "site_id": ["lloc"], "pais": ["US"],
        "superficie_m2": [100.0], "us_principal": ["Office"],
    })


def _lectures(hores=HORES):
    return pd.DataFrame({"building_id": "a", "timestamp": hores, "consum_kwh": 10.0})


def _meteo_marcada(hores=HORES):
    # La temperatura codifica l'hora: si la unió es desplacés, el valor no quadraria.
    return pd.DataFrame({
        "site_id": "lloc", "timestamp": hores,
        "temperatura": np.arange(len(hores), dtype=float),
        "humitat": 50.0, "radiacio": 0.0, "precipitacio": 0.0, "font": "prova",
    })


def _hora_esperada(df):
    return ((df["timestamp"] - HORES[0]) / pd.Timedelta(hours=1)).astype(float)


def test_cada_lectura_rep_la_meteo_de_la_seva_hora():
    df = construir_features(_lectures(), _edificis(), _meteo_marcada())
    assert df["temperatura"].notna().all()
    np.testing.assert_array_equal(df["temperatura"].to_numpy(), _hora_esperada(df).to_numpy())


def test_ordre_de_les_taules_no_afecta_l_alineacio():
    lectures = _lectures().sample(frac=1, random_state=1)
    meteo = _meteo_marcada().sample(frac=1, random_state=2)
    df = construir_features(lectures, _edificis(), meteo)
    np.testing.assert_array_equal(df["temperatura"].to_numpy(), _hora_esperada(df).to_numpy())


def test_hora_absent_no_s_omple_amb_l_hora_veina():
    meteo = _meteo_marcada()
    meteo = meteo[meteo["timestamp"] != HORES[10]]
    df = construir_features(_lectures(), _edificis(), meteo)
    fila = df.loc[df["timestamp"] == HORES[10]]
    assert fila["temperatura"].isna().all()
    assert df["temperatura"].notna().sum() == len(HORES) - 1


def test_meteo_desplacada_una_hora_es_detecta():
    # Amb marques a la mitja hora no hi ha cap coincidència: la unió no arrodoneix.
    meteo = _meteo_marcada(HORES + pd.Timedelta(minutes=30))
    df = construir_features(_lectures(), _edificis(), meteo)
    assert df["temperatura"].isna().all()
    # Amb una hora de retard, el valor de cada lectura correspon a l'hora anterior.
    retard = _meteo_marcada(HORES + pd.Timedelta(hours=1))
    df = construir_features(_lectures(), _edificis(), retard)
    comuns = df["temperatura"].notna()
    assert ((_hora_esperada(df)[comuns] - df.loc[comuns, "temperatura"]) == 1).all()


def test_completar_buits_conserva_la_rejilla_horaria():
    meteo = _meteo_marcada().drop(columns="font")
    meteo["font"] = "bdg2"
    meteo = meteo[~meteo["timestamp"].isin(HORES[5:7])]
    completa = completar_buits(meteo)
    assert list(pd.to_datetime(completa["timestamp"])) == list(HORES)
    df = construir_features(_lectures(), _edificis(), completa)
    np.testing.assert_allclose(df["temperatura"].to_numpy(), _hora_esperada(df).to_numpy())


def test_nasa_hora_aaaammddhh_coincideix_amb_la_lectura():
    claus = [h.strftime("%Y%m%d%H") for h in HORES]
    resposta = {"properties": {"parameter": {
        "T2M": {c: float(i) for i, c in enumerate(claus)},
        "RH2M": {c: 50.0 for c in claus},
        "ALLSKY_SFC_SW_DWN": {c: 0.0 for c in claus},
        "PRECTOTCORR": {c: 0.0 for c in claus},
    }}}
    meteo = parsejar_resposta_nasa(resposta, "lloc")
    df = construir_features(_lectures(), _edificis(), meteo)
    np.testing.assert_array_equal(df["temperatura"].to_numpy(), _hora_esperada(df).to_numpy())


def test_bdg2_conserva_les_hores_del_fitxer():
    brut = pd.DataFrame({
        "site_id": "lloc", "timestamp": HORES.strftime("%Y-%m-%d %H:%M:%S"),
        "airTemperature": np.arange(len(HORES), dtype=float),
        "dewTemperature": 0.0, "cloudCoverage": 0.0, "precipDepth1HR": 0.0,
    })
    meteo = meteo_des_de_bdg2(brut, {"lloc": 40.0})
    df = construir_features(_lectures(), _edificis(), meteo)
    np.testing.assert_array_equal(df["temperatura"].to_numpy(), _hora_esperada(df).to_numpy())
