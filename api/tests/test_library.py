"""
The library-based time series and observation sources pass per-request
options as per-call arguments
"""

from datetime import date, datetime, timedelta, timezone

import meteostat as ms
import pandas as pd
import pytest

from meteostat_api.core import catalog
from meteostat_api.sources import Interpolation, PointRequest, TimeSeriesRequest
from meteostat_api.sources.library import (
    LibraryObservationSource,
    LibraryTimeSeriesSource,
)

BERLIN = timezone(timedelta(hours=1))


class FakeTimeSeries:
    def __init__(self, df):
        self.df = df

    def fetch(self, sources=False):
        return None if self.df is None else self.df.copy()


def _hourly_df():
    index = pd.DatetimeIndex(
        ["2024-01-01 00:00", "2024-01-01 01:00"], name="time"
    ).tz_localize("UTC")
    return pd.DataFrame({"temp": [1.0, 2.0], "temp_source": ["metar", "metar"]}, index)


@pytest.fixture
def calls(monkeypatch):
    calls = []

    def fake(name, df=None):
        def fn(*args, **kwargs):
            calls.append((name, args, kwargs))
            return FakeTimeSeries(df)

        return fn

    monkeypatch.setattr(ms, "hourly", fake("hourly", _hourly_df()))
    monkeypatch.setattr(ms, "daily", fake("daily"))
    monkeypatch.setattr(ms, "monthly", fake("monthly"))
    monkeypatch.setattr(
        ms,
        "interpolate",
        lambda ts, point, **kwargs: calls.append(("interpolate", (point,), kwargs))
        or ts,
    )
    return calls


def test_hourly(calls):
    request = TimeSeriesRequest(
        "hourly",
        ["temp"],
        datetime(2024, 1, 1, 1, tzinfo=BERLIN),
        datetime(2024, 1, 1, 3, tzinfo=BERLIN),
        model=False,
    )
    result = LibraryTimeSeriesSource().station("10637", request)

    name, args, kwargs = calls[0]
    assert name == "hourly"
    assert args[0] == "10637"
    assert args[1] == datetime(2024, 1, 1, 0, tzinfo=timezone.utc)
    assert kwargs["timezone"] == "UTC"
    assert kwargs["model"] is False
    assert kwargs["parameters"] == [ms.Parameter.TEMP]
    assert str(result.df.index.tz) == "UTC"


def test_daily_without_data(calls):
    request = TimeSeriesRequest("daily", ["prcp"], date(2024, 1, 1), date(2024, 1, 2))
    result = LibraryTimeSeriesSource().station("10637", request)

    assert result.df is None
    assert calls[0][2]["model"] is True


@pytest.mark.parametrize(
    "start, end",
    [(date(2024, 9, 1), None), (None, date(2000, 12, 31))],
)
def test_monthly_open_period(calls, start, end):
    request = TimeSeriesRequest("monthly", ["temp"], start, end)
    LibraryTimeSeriesSource().station("10637", request)

    _, args, _ = calls[0]
    # The library only limits the period if both bounds are given
    assert args[1] is not None and args[2] is not None
    assert args[1] == (start or date(1700, 1, 1))
    if end is None:
        assert args[2] >= date.today()


def test_monthly_without_period(calls):
    request = TimeSeriesRequest("monthly", ["temp"])
    LibraryTimeSeriesSource().station("10637", request)

    assert calls[0][1][1:] == (None, None)


def test_point(calls):
    request = TimeSeriesRequest(
        "hourly",
        ["temp"],
        datetime(2024, 1, 1, tzinfo=timezone.utc),
        datetime(2024, 1, 1, 1, tzinfo=timezone.utc),
    )
    point = PointRequest(
        50.1,
        8.7,
        None,
        ["10637", "D1424"],
        interpolation=Interpolation(5000, 50, 10.0, 2.0, 6.5, 50),
    )
    LibraryTimeSeriesSource().point(point, request)

    assert calls[0][1][0] == ["10637", "D1424"]
    name, args, kwargs = calls[1]
    assert name == "interpolate"
    assert args[0].elevation is None
    assert kwargs["distance_threshold"] == 5000
    assert kwargs["lapse_rate"] == 6.5


def test_observations(calls):
    end = datetime(2024, 1, 1, 2, tzinfo=timezone.utc)
    df = LibraryObservationSource().hourly(
        "10637", end - timedelta(hours=3), end, ["temp"]
    )

    _, _, kwargs = calls[0]
    assert kwargs["providers"] == [ms.Provider.OBSERVATIONS]
    assert list(df.columns) == ["temp", "temp_source"]


def test_default_normals_period():
    assert catalog.DEFAULT_NORMALS_PERIOD == (1991, 2020)
