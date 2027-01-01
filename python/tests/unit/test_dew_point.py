"""
Test the dew point of Meteostat's hourly data

The code is licensed under the MIT license.
"""

from datetime import datetime

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.core.providers import provider_service
from meteostat.providers.meteostat import hourly as hourly_provider
from meteostat.providers.meteostat import observations
from meteostat.typing import Station
from meteostat.utils.data import stations_to_df
from meteostat.utils.conversions import temp_dwpt_to_rhum, temp_rhum_to_dwpt

P = ms.Parameter
START, END = datetime(2024, 1, 1), datetime(2024, 1, 1, 2)


def _df(rows) -> pd.DataFrame:
    """Rows of hour, source, temperature and humidity"""
    index = pd.MultiIndex.from_tuples(
        [(pd.Timestamp(2024, 1, 1, hour), source) for hour, source, *_ in rows],
        names=["time", "source"],
    )
    return pd.DataFrame(
        {"temp": [r[2] for r in rows], "rhum": [r[3] for r in rows]},
        index=index,
        dtype="float64",
    )


@pytest.fixture
def no_observations(mocker):
    mocker.patch.object(observations, "fetch", return_value=None)


def test_conversion():
    temp = pd.Series([20.0, 20.0, 5.0, 12.0, None, 20.0, 20.0])
    inverse = temp_dwpt_to_rhum({"temp": 12.0, "dwpt": -3.0})
    rhum = pd.Series([50.0, 100.0, 103.0, inverse, 50.0, None, 0.0])
    assert temp_rhum_to_dwpt(temp, rhum).tolist() == pytest.approx(
        [9.26, 20, 5, -3, np.nan, np.nan, np.nan], abs=0.01, nan_ok=True
    )


def _hourly(
    mocker, hourly=None, observed=None, parameters=(P.TEMP, P.RHUM, P.DWPT), **args
):
    """Hourly data of a station with the given rows of both providers"""
    mocker.patch.object(
        hourly_provider, "get_df", return_value=_df(hourly) if hourly else None
    )
    raw = (
        pd.concat([_df(observed)], keys=["10637"], names=["station"])
        if observed
        else None
    )
    mocker.patch.object(observations, "get_df", return_value=raw)
    # It only covers the last few days
    provider = provider_service.get_provider(ms.Provider.OBSERVATIONS)
    mocker.patch.object(provider, "start", START.date())
    return ms.hourly(
        Station(id="10637"), START, END, parameters=list(parameters), **args
    )


def test_from_the_returned_values(mocker):
    # The temperature is from one source, the humidity from another which
    # has a (higher) temperature as well
    ts = _hourly(mocker, [(0, "dwd_hourly", 5, None), (0, "metar", 6, 100)])
    df = ts.fetch(sources=True)
    assert df is not None
    row = df.iloc[0]
    assert (row["temp"], row["rhum"], row["dwpt"]) == (5, 100, 5)
    assert row["dwpt_source"] == "dwd_hourly metar"


def test_across_providers(mocker):
    hourly, observed = [(0, "dwd_hourly", 20, None)], [(0, "metar", None, 50)]
    df = _hourly(mocker, hourly, observed).fetch(sources=True)
    assert df is not None
    assert df.iloc[0]["dwpt"] == 9.3
    assert df.iloc[0]["dwpt_source"] == "dwd_hourly metar"

    # Also without the temperature and humidity
    df = _hourly(mocker, hourly, observed, [P.DWPT]).fetch()
    assert df is not None
    assert df["dwpt"].tolist() == [9.3]


def test_without_model_data(mocker):
    rows = [
        (0, "dwd_mosmix", 10, 50),
        (0, "dwd_hourly", 20, None),
        (0, "metar", None, 50),
        (1, "dwd_mosmix", 10, 50),
    ]
    df = _hourly(mocker, rows, model=False).fetch(sources=True)
    assert df is not None
    assert df["dwpt"].tolist() == [9.3]
    assert df["dwpt_source"].tolist() == ["dwd_hourly metar"]


def test_missing_values(mocker):
    df = _hourly(mocker, [(0, "metar", 20, None), (1, "metar", None, 50)]).fetch()
    assert df is not None
    assert df["dwpt"].isna().all()
    assert _hourly(mocker).fetch() is None


@pytest.mark.parametrize("parameters", [(P.TEMP, P.RHUM, P.DWPT), (P.DWPT,)])
def test_invalid_values(mocker, parameters):
    # Rejected by fetch(), except for 100.4 %, which is rounded to 100 %
    rows = [(0, "metar", 7, 103), (1, "metar", 70, 79), (2, "metar", 7, 100.4)]
    df = _hourly(mocker, rows, parameters=parameters).fetch()
    assert df is not None
    assert df["dwpt"].dropna().tolist() == [7]
    assert df["dwpt"].dropna().index.hour.tolist() == [2]


def test_reported_dew_points(mocker):
    # Other providers report dew points, which take precedence
    index = pd.MultiIndex.from_tuples(
        [(pd.Timestamp(START), "metar")], names=["time", "source"]
    )
    reported = pd.DataFrame(
        {"temp": [20.0], "rhum": [50.0], "dwpt": [9.0]}, index=index
    )
    mocker.patch("meteostat.providers.noaa.ghcnh.fetch", return_value=reported)
    providers = [ms.Provider.HOURLY, ms.Provider.GHCNH]
    station = Station(id="10637", identifiers={"ghcnh": "X"})
    mocker.patch.object(
        hourly_provider, "get_df", return_value=_df([(0, "metar", 20, 50)])
    )
    df = ms.hourly(
        station, START, END, parameters=[P.DWPT], providers=providers
    ).fetch()
    assert df is not None
    assert df["dwpt"].tolist() == [9.0]


def test_hourly(mocker, no_observations):
    df = _df([(0, "metar", 20, 50), (1, "dwd_mosmix", 20, 50), (2, "metar", 20, 50)])
    mocker.patch.object(hourly_provider, "get_df", return_value=df)
    station = Station(id="10637")

    result = ms.hourly(station, START, END, parameters=[P.DWPT]).fetch(sources=True)
    assert result is not None
    assert list(result.columns) == ["dwpt", "dwpt_source"]
    assert result["dwpt"].tolist() == [9.3] * 3
    assert result["dwpt_source"].tolist() == ["metar", "dwd_mosmix", "metar"]

    observed = ms.hourly(station, START, END, parameters=[P.DWPT], model=False).fetch()
    assert observed is not None and observed["dwpt"].count() == 2

    default = ms.hourly(station, START, END).fetch()
    assert default is not None and "dwpt" not in default.columns


STATIONS = [
    Station(id="A", latitude=50.0, longitude=8.0, elevation=100),
    Station(id="B", latitude=50.1, longitude=8.1, elevation=100),
]


def _interpolate(mocker, parameters, a, b, elevation=1100):
    frames = {"A": _df(a), "B": _df(b)}
    mocker.patch.object(
        hourly_provider, "get_df", side_effect=lambda station, _: frames[station]
    )
    ts = ms.hourly(STATIONS, START, END, parameters=parameters)
    return ms.interpolate(ts, ms.Point(50.05, 8.05, elevation)).fetch(sources=True)


def test_interpolation(mocker, no_observations):
    # Only A has the humidity, B is much colder
    a, b = [(0, "metar", 20, 100)], [(0, "dwd_hourly", 0, None)]
    df = _interpolate(mocker, [P.TEMP, P.RHUM, P.DWPT], a, b)

    assert df is not None
    row = df.iloc[0]
    assert row["temp"] < 10
    assert row["dwpt"] == row["temp"]
    assert set(row["dwpt_source"].split()) == {"metar", "dwd_hourly"}

    # Without the humidity, it's still not above the temperature
    df = _interpolate(mocker, [P.TEMP, P.DWPT], a, b)
    assert df is not None
    assert df.iloc[0]["dwpt"] == df.iloc[0]["temp"]


def test_interpolation_of_dew_points_only(mocker, no_observations):
    rows = [(0, "metar", 20, 100)]
    df = _interpolate(mocker, [P.DWPT], rows, rows)
    assert df is not None
    # Adjusted to the elevation like temperatures
    assert df.iloc[0]["dwpt"] == pytest.approx(13.5)
    assert df.iloc[0]["dwpt_source"] == "metar"


def _with_dew_points(rows):
    """Interpolate rows of station, temperature, humidity and dew point"""
    index = pd.MultiIndex.from_tuples(
        [(station, pd.Timestamp(START), "metar") for station, *_ in rows],
        names=["station", "time", "source"],
    )
    df = pd.DataFrame(
        {
            "temp": [r[1] for r in rows],
            "rhum": [r[2] for r in rows],
            "dwpt": [r[3] for r in rows],
        },
        index=index,
    )
    ts = ms.TimeSeries(
        ms.Granularity.HOURLY,
        stations_to_df(STATIONS),
        df.astype("Float64"),
        START,
        START,
        multi_station=True,
    )
    return ms.interpolate(ts, ms.Point(50.0, 8.0, 100)).fetch()


def test_dew_point_without_temperature():
    rows = [("A", None, None, 15), ("B", None, None, 10)]
    df = _with_dew_points(rows)
    assert df is not None and df["dwpt"].tolist() == [15]


def test_dew_point_of_a_station_at_the_point():
    # Its humidity is missing, B's is used
    rows = [("A", 20, None, 15), ("B", 20, 40, 6)]
    df = _with_dew_points(rows)
    assert df is not None
    assert df.iloc[0].tolist() == [20, 40, 15]
