"""
The library-based time series source passes per-request
options as per-call arguments
"""

from datetime import UTC, date, datetime, timedelta, timezone

import meteostat as ms
import pandas as pd
import pytest

from meteostat_api.core import catalog
from meteostat_api.sources import Interpolation, PointRequest, TimeSeriesRequest
from meteostat_api.sources.library import LibraryTimeSeriesSource

BERLIN = timezone(timedelta(hours=1))


class FakeTimeSeries:
    def __init__(self, df, stations=()):
        self.df = df
        self.stations = pd.DataFrame(index=pd.Index(list(stations), name="id"))

    @property
    def empty(self):
        return self.df is None or self.df.empty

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
            # Stations starting with "EMPTY" have no data
            if isinstance(args[0], str):
                if args[0].startswith("EMPTY"):
                    return FakeTimeSeries(None, [args[0]])
                return FakeTimeSeries(df, [args[0]])
            # Several stations: data with a station level, as in the library
            with_data = [s for s in args[0] if not s.startswith("EMPTY")]
            if df is None or not with_data:
                return FakeTimeSeries(None, args[0])
            return FakeTimeSeries(
                pd.concat([df] * len(with_data), keys=with_data, names=["station"]),
                args[0],
            )

        return fn

    monkeypatch.setattr(ms, "hourly", fake("hourly", _hourly_df()))
    monkeypatch.setattr(ms, "daily", fake("daily"))
    monkeypatch.setattr(ms, "monthly", fake("monthly"))
    monkeypatch.setattr(ms, "annual", fake("annual"))

    def interpolate(ts, point, **kwargs):
        calls.append(("interpolate", (point,), kwargs))
        # One series for the point, without the station level
        df = ts.df
        if df is not None and "station" in df.index.names:
            df = df.xs(df.index.get_level_values("station")[0], level="station")
        return FakeTimeSeries(df)

    monkeypatch.setattr(ms, "interpolate", interpolate)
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
    assert args[1] == datetime(2024, 1, 1, 0, tzinfo=UTC)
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


@pytest.mark.parametrize(
    "start, end, years",
    [
        (None, None, (None, None)),
        (date(1990, 1, 1), None, (1990, None)),
        (None, date(2000, 12, 31), (None, 2000)),
    ],
)
def test_annual(calls, start, end, years):
    request = TimeSeriesRequest("annual", ["temp"], start, end, model=False)
    LibraryTimeSeriesSource().station("10637", request)

    name, args, kwargs = calls[0]
    assert name == "annual"
    assert args == ("10637", *years)
    assert kwargs == {"parameters": [ms.Parameter.TEMP], "model": False}


def test_point(calls):
    request = TimeSeriesRequest(
        "hourly",
        ["temp"],
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 1, 1, 1, tzinfo=UTC),
    )
    point = PointRequest(
        50.1,
        8.7,
        None,
        ["EMPTY1", "10637", "EMPTY2", "D1424", "10640"],
        limit=2,
        interpolation=Interpolation(10.0, 2.0, 6.5),
    )
    result = LibraryTimeSeriesSource().point(point, request)

    # Only as many stations as are still missing are checked at a time, until
    # two of them have data, then these are loaded together for the interpolation
    assert [c[1][0] for c in calls[:3]] == [["EMPTY1", "10637"], ["EMPTY2"], ["D1424"]]
    assert result.stations == ["10637", "D1424"]
    assert calls[3][1][0] == ["10637", "D1424"]
    name, args, kwargs = calls[4]
    assert name == "interpolate"
    assert args[0].elevation is None
    assert kwargs["elevation_weight"] == 10.0
    assert kwargs["power"] == 2.0
    # Meteostat before 2.5 gets the thresholds of later versions' behavior
    assert kwargs.get("distance_threshold", 0) == 0
    assert kwargs.get("lapse_rate_threshold", 0) == 0
    assert kwargs["lapse_rate"] == 6.5


def test_point_reuses_first_batch(calls):
    """If the nearest stations all have data, their data is loaded once"""
    request = TimeSeriesRequest(
        "hourly",
        ["temp"],
        datetime(2024, 1, 1, tzinfo=UTC),
        datetime(2024, 1, 1, 1, tzinfo=UTC),
    )
    point = PointRequest(50.1, 8.7, None, ["10637", "D1424", "10640"], limit=2)
    result = LibraryTimeSeriesSource().point(point, request)

    assert result.stations == ["10637", "D1424"]
    assert [c[0] for c in calls] == ["hourly", "interpolate"]
    assert calls[0][1][0] == ["10637", "D1424"]


def test_point_without_data(calls):
    request = TimeSeriesRequest("daily", ["temp"], date(2024, 1, 1), date(2024, 1, 2))
    point = PointRequest(50.1, 8.7, None, ["EMPTY1", "EMPTY2"])
    result = LibraryTimeSeriesSource().point(point, request)

    assert result.df is None
    assert result.stations == []
    assert "interpolate" not in [c[0] for c in calls]


def test_default_normals_period():
    assert catalog.DEFAULT_NORMALS_PERIOD == (1991, 2020)
