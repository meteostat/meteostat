"""
The library-based sources, using the library offline on the test data
"""

from datetime import date, datetime, timedelta, timezone

import meteostat as ms
import pandas as pd
import pytest
from meteostat.utils.data import reshape_by_source

from meteostat_api.core import catalog
from meteostat_api.sources import (
    Interpolation,
    PointRequest,
    TimeSeriesRequest,
)
from meteostat_api.sources.library import LibraryTimeSeriesSource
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


@pytest.mark.parametrize("parameter, value", [("rhum", 103), ("temp", 70)])
@pytest.mark.parametrize("parameters", [["dwpt"], ["temp", "rhum", "dwpt"]])
def test_dew_point_of_invalid_values(
    requests, monkeypatch, parameters, parameter, value
):
    original = data.timeseries

    def timeseries(granularity, station):
        df = original(granularity, station).copy()
        df.iloc[0, df.columns.get_loc(parameter)] = value
        return df

    monkeypatch.setattr(data, "timeseries", timeseries)
    source = LibraryTimeSeriesSource()
    point = PointRequest(**FRANKFURT, stations=["10637"])
    for result in (
        source.station("10637", _hours(parameters)),
        source.point(point, _hours(parameters)),
    ):
        assert result.df is not None
        known = result.df["dwpt"].notna()
        assert list(known.index[known].hour) == [1, 2]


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
        anomalies=True,
    )
    result = source.station("10637", request)

    assert normals is not None and result.df is not None
    row = result.df.iloc[0]
    assert result.normals_period == (1991, 2020)
    assert result.normals is not None
    assert result.normals["temp"].tolist() == normals["temp"].tolist()
    assert result.normals["temp_source"].notna().all()
    assert row["temp_anomaly"] == pytest.approx(row["temp"] - normals["temp"][7])
    assert "txmx_anomaly" not in result.df.columns
    assert "txmx" not in result.normals.columns


def test_compare_point_with_normals(requests):
    point = PointRequest(**FRANKFURT, stations=["10637", "10640"])
    request = TimeSeriesRequest("daily", ["temp", "rhum"], *JANUARY, anomalies=True)
    result = LibraryTimeSeriesSource().point(point, request)

    assert result.df is not None
    assert result.df["temp_anomaly"].notna().all()
    assert "rhum_anomaly" not in result.df.columns
    # The stations of the time series, not those of the normals
    assert result.stations == ["10637", "10640"]


def test_point_normals_keep_to_their_stations(requests, monkeypatch):
    # Monthly data of the closest station, but too little for normals
    monthly = []
    original = ms.monthly

    def record(stations, *args, **options):
        monthly.append(stations)
        return original(stations, *args, **options)

    monkeypatch.setattr(ms, "monthly", record)
    point = PointRequest(**FRANKFURT, stations=["D1424", "10637"])
    request = TimeSeriesRequest("normals", ["temp", "prcp"])
    result = LibraryTimeSeriesSource().point(point, request)
    assert monthly == [result.stations]


def test_point_comparison_adjusts_normals(requests, monkeypatch):
    # The closest station has no normals, and is 10 degrees warmer
    original_normals, original_monthly = ms.normals, ms.monthly

    def normals(stations, *args, **options):
        others = [s for s in stations if s != "D1424"]
        return original_normals(others, *args, **options) if others else None

    def monthly(stations, *args, **options):
        ts = original_monthly(stations, *args, **options)
        if ts._df is not None and "D1424" in stations:
            rows = ts._df.index.get_level_values("station") == "D1424"
            ts._df.loc[rows, "temp"] += 10
        return ts

    request = TimeSeriesRequest(
        "monthly", ["temp"], date(2023, 1, 1), date(2023, 12, 31), anomalies=True
    )
    source = LibraryTimeSeriesSource()
    stations = ["D1424", "10637"]
    point = PointRequest(**FRANKFURT, stations=stations)
    before = source.point(point, request).df
    monkeypatch.setattr(ms, "normals", normals)
    monkeypatch.setattr(ms, "monthly", monthly)
    after = source.point(point, request).df
    assert before is not None and after is not None
    assert after["temp"].mean() > before["temp"].mean() + 3
    assert after["temp_anomaly"].mean() == pytest.approx(
        before["temp_anomaly"].mean(), abs=1
    )


def test_trends(requests):
    source = LibraryTimeSeriesSource()
    request = TimeSeriesRequest("annual", ["temp", "prcp"], trends=True)
    result = source.station("10637", request)

    assert result.df is not None and result.trends is not None
    assert set(result.trends) == {"temp", "prcp"}
    assert result.trends["temp"].slope > 0
    short = TimeSeriesRequest("annual", ["temp"], date(2010, 1, 1), trends=True)
    assert source.station("10637", short).trends == {}
    plain = TimeSeriesRequest("annual", ["temp"])
    assert source.station("10637", plain).trends is None


def test_default_normals_period():
    assert catalog.DEFAULT_NORMALS_PERIOD == (1991, 2020)


def _change(monkeypatch, name, change):
    """
    Change the stations' data which a function of the library returns
    """
    original = getattr(ms, name)

    def changed(stations, *args, **options):
        ts = original(stations, *args, **options)
        if ts._df is not None:
            change(ts._df, ts._df.index.get_level_values("station"))
        return ts

    monkeypatch.setattr(ms, name, changed)


def _remove(station, parameter):
    def change(df, stations):
        if parameter in df.columns:
            df.loc[stations == station, parameter] = None

    return change


def _year(parameters):
    return TimeSeriesRequest(
        "monthly", parameters, date(2023, 1, 1), date(2023, 12, 31), anomalies=True
    )


def test_point_anomalies_do_not_depend_on_other_parameters(requests, monkeypatch):
    # The closest station is 10 degrees warmer, and only has normals of prcp
    def warmer(df, stations):
        if "temp" in df.columns:
            df.loc[stations == "D1424", "temp"] += 10

    _change(monkeypatch, "monthly", warmer)
    _change(monkeypatch, "normals", _remove("D1424", "temp"))
    source = LibraryTimeSeriesSource()
    point = PointRequest(**FRANKFURT, stations=["D1424", "10637"])
    single = source.point(point, _year(["temp"])).df
    both = source.point(point, _year(["temp", "prcp"])).df

    assert single is not None and both is not None
    assert abs(single["temp_anomaly"].mean()) < 3
    assert list(both["temp_anomaly"]) == pytest.approx(list(single["temp_anomaly"]))
    assert both["prcp_anomaly"].notna().all()


def test_point_normals_match_the_anomalies(requests, monkeypatch):
    # The closest station is warmer and wetter, and has no normals
    def change(df, stations):
        closest = stations == "D1424"
        df.loc[closest, "temp"] += 10
        df.loc[closest, "prcp"] *= 3

    _change(monkeypatch, "monthly", change)
    for parameter in ("temp", "prcp"):
        _change(monkeypatch, "normals", _remove("D1424", parameter))
    point = PointRequest(**FRANKFURT, stations=["D1424", "10637"])
    source = LibraryTimeSeriesSource()
    result = source.point(point, _year(["temp", "prcp"]))
    plain = source.point(point, TimeSeriesRequest("normals", ["temp", "prcp"])).df

    assert result.df is not None and result.normals is not None and plain is not None
    assert result.normals["temp"].mean() > plain["temp"].mean() + 3
    assert result.normals["prcp"].sum() > plain["prcp"].sum() * 1.3
    for parameter in ("temp", "prcp"):
        df = result.df.set_index(result.df.index.month)
        expected = df[parameter] - result.normals[parameter]
        assert list(df[f"{parameter}_anomaly"]) == pytest.approx(
            list(expected), abs=0.11
        )


def test_point_normals_need_data_of_the_same_parameter(requests, monkeypatch):
    # D3136 has data, but no normals. 10637 has normals of both parameters, but
    # only data of prcp.
    _change(monkeypatch, "monthly", _remove("10637", "temp"))
    point = PointRequest(**FRANKFURT, stations=["D3136", "10637", "D1424"], limit=1)
    result = LibraryTimeSeriesSource().point(point, _year(["temp", "prcp"]))

    assert result.df is not None and result.normals is not None
    for parameter in ("temp", "prcp"):
        assert result.normals[parameter].notna().all()
        assert result.df[f"{parameter}_anomaly"].notna().all()


def test_point_dew_point_needs_humidity(requests, monkeypatch):
    # The closest station only has temperatures
    original = data.timeseries

    def timeseries(granularity, station):
        df = original(granularity, station)
        if df is not None and station == "D1424":
            df = df.drop(columns=["rhum", "rhum_source"])
        return df

    monkeypatch.setattr(data, "timeseries", timeseries)
    source = LibraryTimeSeriesSource()
    point = PointRequest(**FRANKFURT, stations=["D1424", "10637"], limit=1)

    result = source.point(point, _hours(["dwpt"]))
    assert result.stations == ["10637"]
    assert result.df is not None and result.df["dwpt"].notna().all()

    result = source.point(point, _hours(["temp", "dwpt"]))
    assert result.stations == ["D1424", "10637"]
    assert result.df is not None
    assert result.df[["temp", "dwpt"]].notna().all(axis=None)


@pytest.mark.parametrize("target", ["station", "point"])
def test_completeness_without_normals(requests, monkeypatch, target):
    # Too few years for climate normals of any period
    original = data.timeseries

    def recent(granularity, station):
        df = original(granularity, station)
        return None if df is None else df[df.index >= "2015"]

    monkeypatch.setattr(data, "timeseries", recent)
    source = LibraryTimeSeriesSource()

    def fetch(*period):
        request = TimeSeriesRequest("normals", ["temp", "prcp"], *period)
        if target == "station":
            return source.station("10637", request)
        return source.point(PointRequest(**FRANKFURT, stations=["10637"]), request)

    # 6 of 30 years
    assert fetch().df is None
    assert fetch().completeness == fetch(1991, 2020).completeness == 20


def _snow(monkeypatch, depths):
    """
    Stations with a snow depth; all others have none
    """
    original = data.timeseries

    def timeseries(granularity, station):
        df = original(granularity, station)
        if df is None:
            return None
        df = df.drop(columns=["snwd", "snwd_source"], errors="ignore")
        if station in depths:
            df["snwd"] = depths[station]
            df["snwd_source"] = "dwd_hourly"
        return df

    monkeypatch.setattr(data, "timeseries", timeseries)


def test_point_snow_depth_of_the_nearest_stations_which_measure_it(
    requests, monkeypatch
):
    # One of the two closest stations reports snow, those behind them don't
    _snow(monkeypatch, {"10640": 6, "10641": 0, "10637": 0})
    source = LibraryTimeSeriesSource()
    stations = ["D1424", "10640", "10641", "10637"]
    point = PointRequest(**FRANKFURT, stations=stations, limit=3)
    limited = PointRequest(**FRANKFURT, stations=stations[:2], limit=3)

    result = source.point(point, _hours(["temp", "snwd"]))
    temp = source.point(point, _hours(["temp"])).df
    assert result.df is not None and temp is not None
    assert list(result.df["snwd"]) == [0, 0, 0]
    assert result.stations == stations
    # The other parameters still come from the three closest stations
    assert list(result.df["temp"]) == list(temp["temp"])

    df = source.point(limited, _hours(["temp", "snwd"])).df
    assert df is not None and list(df["snwd"]) == [6, 6, 6]


def test_point_without_snow_depth(requests, monkeypatch):
    _snow(monkeypatch, {})
    point = PointRequest(**FRANKFURT, stations=["D1424", "10637"])
    source = LibraryTimeSeriesSource()
    df = source.point(point, _hours(["temp", "snwd"])).df
    assert df is not None and df["temp"].notna().all()
    assert source.point(point, _hours(["snwd"])).df is None


def test_point_anomalies_do_not_depend_on_snow_depth_stations(requests, monkeypatch):
    # 10637 has temperatures and normals, but is only used for its snow depth:
    # the data and normals still come from the same station
    _snow(monkeypatch, {"10637": 0})
    point = PointRequest(**FRANKFURT, stations=["D1424", "10637"], limit=1)
    source = LibraryTimeSeriesSource()

    def anomalies(parameters):
        request = TimeSeriesRequest("daily", parameters, *JANUARY, anomalies=True)
        df = source.point(point, request).df
        assert df is not None
        return df[["temp_anomaly", "prcp_anomaly"]]

    expected = anomalies(["temp", "prcp"])
    assert expected.notna().any().all()
    pd.testing.assert_frame_equal(anomalies(["temp", "prcp", "snwd"]), expected)


def test_point_normals_leave_out_snow_depth_stations(requests, monkeypatch):
    # D1424 only has precipitation and D3136 only temperatures. 10637 is 10
    # degrees colder and has both, but is only used for its snow depth.
    original = data.timeseries
    monkeypatch.setattr(
        data, "timeseries", lambda granularity, _: original(granularity, "10637")
    )
    _snow(monkeypatch, {"10637": 0})

    def change(df, stations):
        if "temp" in df.columns:
            df.loc[stations == "D1424", "temp"] = None
            df.loc[stations == "10637", "temp"] -= 10
        if "prcp" in df.columns:
            df.loc[stations == "D3136", "prcp"] = None

    _change(monkeypatch, "daily", change)
    _change(monkeypatch, "normals", change)
    point = PointRequest(**FRANKFURT, stations=["D1424", "D3136", "10637"], limit=2)
    source = LibraryTimeSeriesSource()

    def anomalies(parameters):
        request = TimeSeriesRequest("daily", parameters, *JANUARY, anomalies=True)
        df = source.point(point, request).df
        assert df is not None
        return df[["temp", "temp_anomaly"]]

    expected = anomalies(["temp", "prcp"])
    assert expected.notna().all(axis=None)
    pd.testing.assert_frame_equal(anomalies(["temp", "prcp", "snwd"]), expected)
