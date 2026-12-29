"""
Test the interpolation of peak gusts (gust excess over the wind speed)

The code is licensed under the MIT license.
"""

import numpy as np
import pandas as pd
from meteostat.api.interpolate import (
    _GUST_EXCESS,
    _add_gust_excess,
    _apply_gust_excess,
)


def test_excess_of_stations_with_gusts_and_wind_speeds():
    df = pd.DataFrame(
        {
            "wspd": [10.0, 12.0, 8.0, np.nan],
            "wpgt": [25.0, np.nan, 6.0, 30.0],
            "wspd_source": ["dwd_hourly", "metno_forecast", "dwd_hourly", None],
            "wpgt_source": ["dwd_poi", None, "dwd_poi", "dwd_poi"],
        }
    )
    df = _add_gust_excess(df)
    # Gusts below the wind speed (bad data) don't make the excess negative
    excess = df[_GUST_EXCESS]
    assert excess.iloc[0] == 15.0
    assert np.isnan(excess.iloc[1]) and np.isnan(excess.iloc[3])
    assert excess.iloc[2] == 0.0
    assert df[f"{_GUST_EXCESS}_source"].iloc[0] == "dwd_poi dwd_hourly"


def test_no_excess_without_gusts():
    df = pd.DataFrame({"wspd": [10.0], "temp": [5.0]})
    assert _GUST_EXCESS not in _add_gust_excess(df)


def test_gusts_are_wind_speed_plus_excess():
    result = pd.DataFrame(
        {"wspd": [10.0, 12.0], "wpgt": [8.0, 20.0], _GUST_EXCESS: [6.0, np.nan]}
    )
    result = _apply_gust_excess(result)
    assert _GUST_EXCESS not in result
    # Without an excess, the direct gust is kept, but not below the wind speed
    assert result["wpgt"].tolist() == [16.0, 20.0]


def test_gusts_never_below_wind_speed():
    result = pd.DataFrame({"wspd": [10.0, np.nan], "wpgt": [8.0, 15.0]})
    assert _apply_gust_excess(result)["wpgt"].tolist() == [10.0, 15.0]
