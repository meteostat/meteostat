"""
The library-based sources, using the library offline on the test data
"""

from datetime import date, datetime, timedelta, timezone

import meteostat as ms
import pytest
from meteostat.utils.data import reshape_by_source

from meteostat_api.core import catalog
from meteostat_api.sources import Interpolation, PointRequest, TimeSeriesRequest
from meteostat_api.sources.library import LibraryClimateSource, LibraryTimeSeriesSource
from tests import data

BERLIN = timezone(timedelta(hours=1))
JANUARY = (date(2024, 1, 1), date(2024, 1, 31))
FRANKFURT = {"latitude": 50.11, "longitude": 8.68, "elevation": 112}


@pytest.fixture
def requests(monkeypatch):
    """
    Read the library's data from the test data, and record the requests
    """
    requests = []

    def provider(granularity):
        def fetch(request):
            requests.append((granularity, request.station.id, request))
            df = data.timeseries(granularity, request.station.id)
            return None if df is None else reshape_by_source(df)

        return fetch

    for granularity in ("hourly", "daily", "monthly"):
        monkeypatch.setattr(
            f"meteostat.providers.meteostat.{granularity}.fetch", provider(granularity)
        )
    for name in ("observations", "daily_derived", "monthly_derived"):
        monkeypatch.setattr(
            f"meteostat.providers.meteostat.{name}.fetch", lambda request: None
        )
    monkeypatch.setattr("meteostat.api.stations._stations_df", data.stations)
    monkeypatch.setattr("meteostat.api.station._stations_df", data.stations)
    return requests


def _loaded(requests):
    return [station for _, station, _ in requests]


def _hours(parameters, **options):
    return TimeSeriesRequest(
        "hourly",
        parameters,
        datetime(2024, 1, 1, 1, tzinfo=BERLIN),
        datetime(2024, 1, 1, 3, tzinfo=BERLIN),
        **options,
    )


def test_hourly(requests):
    df = LibraryTimeSeriesSource().station("10637", _hours(["temp"])).df

    assert df is not None
    assert str(df.index.tz) == "UTC"
    assert list(df.index.hour) == [0, 1, 2]
    assert list(df.columns) == ["temp", "temp_source"]


def test_model_data_is_optional(requests):
    source = LibraryTimeSeriesSource()
    for model in (True, False):
        source.station("10637", _hours(["temp"], model=model))
        assert requests[-1][2].model is model


def test_dew_point(requests):
    df = LibraryTimeSeriesSource().station("10637", _hours(["dwpt"])).df

    # 7.0 °C and 79 %
    assert df is not None
    assert df["dwpt"].iloc[0] == pytest.approx(3.6, abs=0.05)
    assert df["dwpt_source"].iloc[0] == "dwd_hourly"


def test_without_data(requests):
    request = TimeSeriesRequest("daily", ["prcp"], *JANUARY)
    assert LibraryTimeSeriesSource().station("D5225", request).df is None


@pytest.mark.parametrize(
    "start, end, first, last",
    [
        (date(2020, 1, 1), None, "2020-01", "2024"),
        (None, date(1992, 12, 31), "1991-01", "1992-12"),
        (None, None, "1991-01", "2024"),
    ],
)
def test_monthly_open_period(requests, start, end, first, last):
    request = TimeSeriesRequest("monthly", ["temp"], start, end)
    df = LibraryTimeSeriesSource().station("10637", request).df

    assert df is not None
    assert df.index[0].strftime("%Y-%m") == first
    assert df.index[-1].strftime("%Y-%m").startswith(last)


def test_annual(requests):
    request = TimeSeriesRequest(
        "annual", ["temp"], date(1995, 1, 1), date(1996, 12, 31)
    )
    df = LibraryTimeSeriesSource().station("10637", request).df

    assert df is not None
    assert list(df.index.year) == [1995, 1996]


def test_point(requests):
    # There's no data of D5225
    point = PointRequest(
        **FRANKFURT,
        stations=["D5225", "10637", "D1424", "10640"],
        limit=2,
        interpolation=Interpolation(300, 1.5, 6.5),
    )
    request = TimeSeriesRequest("daily", ["temp"], *JANUARY)
    result = LibraryTimeSeriesSource().point(point, request)

    assert result.stations == ["10637", "D1424"]
    assert result.df is not None and len(result.df) == 31
    # Only as many stations as are missing are loaded, each once
    assert _loaded(requests) == ["D5225", "10637", "D1424"]


def test_point_without_data(requests):
    point = PointRequest(**FRANKFURT, stations=["D5225"])
    for granularity, period in (("daily", JANUARY), ("normals", (1991, 2020))):
        request = TimeSeriesRequest(granularity, ["temp"], *period)
        result = LibraryTimeSeriesSource().point(point, request)
        assert result.df is None
        assert result.stations == []


def test_normals(requests):
    request = TimeSeriesRequest("normals", ["temp", "prcp"], 1991, 2020)
    result = LibraryTimeSeriesSource().station("10637", request)

    assert result.df is not None and list(result.df.index) == list(range(1, 13))
    assert result.normals_period == (1991, 2020)
    assert result.completeness == 100
    assert result.climate == "Cfb"


def test_latest_normals(requests):
    source = LibraryTimeSeriesSource()
    request = TimeSeriesRequest("normals", ["temp", "prcp"])

    assert source.station("10637", request).normals_period == (1991, 2020)
    without = source.station("D5225", request)
    assert without.df is None
    assert without.normals_period is None

    point = PointRequest(**FRANKFURT, stations=["10637", "D1424"])
    result = source.point(point, request)
    assert result.normals_period == (1991, 2020)
    assert result.climate == "Cfb"
    assert result.stations


def test_compare_with_normals(requests):
    source = LibraryTimeSeriesSource()
    normals = source.station(
        "10637", TimeSeriesRequest("normals", ["temp"], 1991, 2020)
    ).df
    request = TimeSeriesRequest(
        "monthly",
        ["temp", "txmx"],
        date(2023, 7, 1),
        date(2023, 7, 31),
        normals=True,
    )
    result = source.station("10637", request)

    assert normals is not None and result.df is not None
    row = result.df.iloc[0]
    assert result.normals_period == (1991, 2020)
    assert row["temp_normal"] == normals["temp"][7]
    assert row["temp_anomaly"] == pytest.approx(row["temp"] - row["temp_normal"])
    assert row["temp_normal_source"]
    assert "txmx_normal" not in result.df.columns


def test_compare_point_with_normals(requests):
    point = PointRequest(**FRANKFURT, stations=["10637", "10640"])
    request = TimeSeriesRequest("daily", ["temp", "rhum"], *JANUARY, normals=True)
    result = LibraryTimeSeriesSource().point(point, request)

    assert result.df is not None
    assert result.df["temp_normal"].notna().all()
    assert "rhum_normal" not in result.df.columns
    # The stations of the time series, not those of the normals
    assert result.stations == ["10637", "10640"]


def test_trends(requests):
    request = TimeSeriesRequest("annual", ["temp", "prcp"])
    trends = LibraryClimateSource().trends("10637", request)

    assert set(trends) == {"temp", "prcp"}
    assert trends["temp"].slope > 0
    short = TimeSeriesRequest("annual", ["temp"], date(2010, 1, 1))
    assert LibraryClimateSource().trends("10637", short) == {}


def test_reference_station(requests, monkeypatch):
    calls = []

    def find(point, radius, exclude):
        calls.append((point.latitude, point.elevation, radius, exclude))
        return ms.Station(id="10637") if exclude is None else None

    monkeypatch.setattr(ms, "reference_station", find)
    source = LibraryClimateSource()

    assert source.reference_station(50.1, 8.7, 112, 100000) == "10637"
    assert source.reference_station(50.1, 8.7, None, 5000, "10637") is None
    assert calls == [(50.1, 112, 100000, None), (50.1, None, 5000, "10637")]


def test_default_normals_period():
    assert catalog.DEFAULT_NORMALS_PERIOD == (1991, 2020)
