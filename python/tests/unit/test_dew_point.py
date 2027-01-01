"""
Test the dew point of Meteostat's hourly data

The code is licensed under the MIT license.
"""

from datetime import datetime

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.providers.meteostat import hourly as hourly_provider
from meteostat.providers.meteostat import observations
from meteostat.providers.meteostat.shared import add_dew_point
from meteostat.typing import ProviderRequest, Station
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


def _request(*parameters: ms.Parameter) -> ProviderRequest:
    return ProviderRequest(Station(id="10637"), list(parameters), START, END)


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


def test_each_source_has_its_dew_point():
    df = _df([(0, "metar", 20, 50), (0, "dwd_hourly", 20, 100), (1, "metar", 5, None)])
    result = add_dew_point(df, _request(P.DWPT))

    assert result is not None
    assert result["dwpt"].tolist() == pytest.approx(
        [9.26, 20, np.nan], 0.01, nan_ok=True
    )
    # The original may be cached
    assert "dwpt" not in df.columns


def test_sources_are_combined():
    df = _df(
        [
            (0, "dwd_mosmix", 10, None),
            (0, "dwd_hourly", 20, None),
            (0, "metar", None, 100),
        ]
    )
    result = add_dew_point(df, _request(P.DWPT))

    assert result is not None
    assert len(result) == 4
    row = result.xs("dwd_hourly metar", level="source")
    assert row["dwpt"].tolist() == pytest.approx([20])
    assert row["temp"].isna().all()


def test_only_on_request():
    df = _df([(0, "metar", 20, 50)])
    assert add_dew_point(df, _request(P.TEMP)) is df
    assert add_dew_point(None, _request(P.DWPT)) is None
    dry = df[["temp"]]
    assert add_dew_point(dry, _request(P.DWPT)) is dry


@pytest.mark.parametrize("provider", ["hourly", "observations"])
def test_providers(mocker, provider):
    df = _df([(0, "metar", 20, 50)])
    if provider == "hourly":
        mocker.patch.object(hourly_provider, "get_df", return_value=df)
        result = hourly_provider.fetch(_request(P.DWPT))
    else:
        raw = pd.concat([df], keys=["10637"], names=["station"])
        mocker.patch.object(observations, "get_df", return_value=raw)
        result = observations.fetch(_request(P.DWPT))
    assert result is not None
    assert result["dwpt"].tolist() == pytest.approx([9.26], abs=0.01)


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
