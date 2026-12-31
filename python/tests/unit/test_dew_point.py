"""
Test ms.dew_point()

The code is licensed under the MIT license.
"""

import math

import pandas as pd
import pytest

import meteostat as ms
from meteostat.utils.conversions import temp_dwpt_to_rhum


def test_scalars():
    assert ms.dew_point(20, 50) == pytest.approx(9.26, abs=0.01)
    assert ms.dew_point(20, 100) == pytest.approx(20)


def test_reverses_the_relative_humidity():
    rhum = temp_dwpt_to_rhum({"temp": 12.0, "dwpt": -3.0})
    assert rhum is not None
    assert ms.dew_point(12.0, rhum) == pytest.approx(-3.0)


def test_supersaturation_counts_as_saturated():
    assert ms.dew_point(5, 103) == pytest.approx(5)


@pytest.mark.parametrize("temp,rhum", [(5, 0), (5, -1), (math.nan, 50), (5, math.nan)])
def test_missing(temp, rhum):
    assert math.isnan(ms.dew_point(temp, rhum))


def test_series_with_missing_values():
    index = pd.date_range("2024-01-01", periods=3, freq="h")
    temp = pd.Series([20, None, 20], index=index, dtype="Float64")
    rhum = pd.Series([50, 50, None], index=index, dtype="Int64")
    result = ms.dew_point(temp, rhum)

    assert result.index.equals(index)
    assert result.name == "dwpt"
    assert result.iloc[0] == pytest.approx(9.26, abs=0.01)
    assert result.isna().tolist() == [False, True, True]
