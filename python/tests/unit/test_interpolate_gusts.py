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
    _point_gusts,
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


def test_gusts_of_a_station_at_the_point_are_kept():
    # The station at the point has a gust, but no wind speed: the other
    # stations' wind speed and excess don't replace its gust
    time = pd.Timestamp("2024-01-01")
    df = pd.DataFrame(
        {"distance": [0.0, 5000.0], "wspd": [np.nan, 10.0], "wpgt": [40.0, 15.0]},
        index=pd.MultiIndex.from_tuples(
            [(time, "A"), (time, "B")], names=["time", "station"]
        ),
    )
    gusts = _point_gusts(df)
    result = pd.DataFrame(
        {"wspd": [10.0], "wpgt": [40.0], _GUST_EXCESS: [5.0]},
        index=pd.Index([time], name="time"),
    )
    assert _apply_gust_excess(result, gusts)["wpgt"].tolist() == [40.0]
    # Without it, the gust is rebuilt from the other stations
    result[_GUST_EXCESS] = [5.0]
    assert _apply_gust_excess(result)["wpgt"].tolist() == [15.0]


def test_no_point_gusts_without_a_station_at_the_point():
    df = pd.DataFrame(
        {"distance": [1000.0], "wspd": [10.0], "wpgt": [20.0]},
        index=pd.MultiIndex.from_tuples(
            [(pd.Timestamp("2024-01-01"), "A")], names=["time", "station"]
        ),
    )
    assert _point_gusts(df) is None


def test_estimated_wind_speed_is_not_above_a_measured_gust():
    time = pd.Timestamp("2024-01-01")
    df = pd.DataFrame(
        {"distance": [0.0, 5000.0], "wspd": [np.nan, 45.0], "wpgt": [40.0, 60.0]},
        index=pd.MultiIndex.from_tuples(
            [(time, "A"), (time, "B")], names=["time", "station"]
        ),
    )
    result = pd.DataFrame(
        {"wspd": [45.0], "wpgt": [40.0], _GUST_EXCESS: [15.0]},
        index=pd.Index([time], name="time"),
    )
    result = _apply_gust_excess(result, _point_gusts(df))
    assert result["wpgt"].tolist() == [40.0]
    assert result["wspd"].tolist() == [40.0]


def test_measurements_at_the_point_are_used_as_they_are():
    # The station at the point has both: nothing is changed, even if its
    # gust is below its wind speed
    time = pd.Timestamp("2024-01-01")
    df = pd.DataFrame(
        {"distance": [0.0], "wspd": [20.0], "wpgt": [18.0]},
        index=pd.MultiIndex.from_tuples([(time, "A")], names=["time", "station"]),
    )
    result = pd.DataFrame(
        {"wspd": [20.0], "wpgt": [18.0], _GUST_EXCESS: [np.nan]},
        index=pd.Index([time], name="time"),
    )
    result = _apply_gust_excess(result, _point_gusts(df))
    assert result[["wspd", "wpgt"]].iloc[0].tolist() == [20.0, 18.0]
