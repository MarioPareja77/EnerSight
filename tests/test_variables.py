"""Primeres comprovacions de M3: resposta NASA i humitat relativa (tasca 4.1)."""

import numpy as np
import pandas as pd
import pytest

from enersight.variables.meteo import (
    COLUMNES, humitat_relativa, parsejar_resposta_nasa,
)


def test_parseig_resposta_nasa_power(resposta_nasa):
    df = parsejar_resposta_nasa(resposta_nasa, "prova")
    assert list(df.columns) == COLUMNES
    assert df["timestamp"].tolist() == list(
        pd.date_range("2016-01-01", periods=2, freq="h")
    )
    assert df["temperatura"].iloc[0] == 12.5
    assert pd.isna(df["temperatura"].iloc[1])
    assert df["site_id"].eq("prova").all()
    assert df["font"].eq("nasa_power").all()


def test_humitat_relativa_magnus():
    assert humitat_relativa(20.0, 20.0) == pytest.approx(100.0)
    assert 0 < humitat_relativa(30.0, 10.0) < 40
    assert np.isnan(humitat_relativa(np.nan, 10.0))
