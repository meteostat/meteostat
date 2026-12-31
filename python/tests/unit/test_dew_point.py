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


def test_series_and_number():
    index = pd.date_range("2024-01-01", periods=2, freq="h")
    temp = pd.Series([20.0, 10.0], index=index)
    result = ms.dew_point(temp, 100)
    assert result.index.equals(index)
    assert result.tolist() == pytest.approx([20, 10])
    assert ms.dew_point(20, pd.Series([100, 50], index=index)).iloc[1] == pytest.approx(
        9.26, abs=0.01
    )


def test_other_types():
    with pytest.raises(TypeError):
        ms.dew_point([1.0, 2.0], [50.0, 50.0])  # type: ignore[call-overload]
