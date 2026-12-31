"""
Test ms.nearest()

The code is licensed under the MIT license.
"""

from datetime import datetime

import pandas as pd
import pytest

import meteostat as ms

START, END = datetime(2024, 1, 1), datetime(2024, 1, 2)


class Source:
    """Daily data of a few stations, which records what is requested"""

    def __init__(self, data):
        self.data = data
        self.requests = []

    def __call__(self, ids):
        self.requests.append(ids)
        rows = {
            (station, START, "dwd_daily"): {"temp": self.data[station]}
            for station in ids
            if station in self.data
        }
        df = None
        if rows:
            df = pd.DataFrame.from_dict(rows, orient="index").astype("Float64")
            df.index = pd.MultiIndex.from_tuples(
                df.index, names=["station", "time", "source"]
            )
        stations = pd.DataFrame(
            {
                "latitude": [50.0 + int(i) / 10 for i in ids],
                "longitude": 8.0,
                "elevation": 100,
            },
            index=pd.Index(ids, name="id"),
        )
        return ms.TimeSeries(
            ms.Granularity.DAILY, stations, df, START, END, multi_station=True
        )


def test_skips_stations_without_data():
    source = Source({"1": 1.0, "3": 3.0, "4": 4.0, "5": 5.0})
    ts = ms.nearest(source, ["1", "2", "3", "4", "5"], limit=3)

    assert ts is not None
    assert list(ts.stations.index) == ["1", "3", "4"]
    # Only as many stations as are missing are loaded
    assert source.requests == [["1", "2", "3"], ["4"]]
    df = ts.fetch()
    assert df is not None
    assert df["temp"].tolist() == [1.0, 3.0, 4.0]


def test_invalid_values_do_not_count():
    ts = ms.nearest(Source({"1": 500.0, "2": 2.0}), ["1", "2"], limit=1)
    assert ts is not None
    assert list(ts.stations.index) == ["2"]


def test_fewer_stations_than_the_limit():
    ts = ms.nearest(Source({"2": 2.0}), ["1", "2"])
    assert ts is not None
    assert list(ts.stations.index) == ["2"]


@pytest.mark.parametrize("ids", [[], ["1", "2"]])
def test_no_data(ids):
    assert ms.nearest(Source({}), ids) is None


def test_accepts_nearby_stations():
    stations = pd.DataFrame({"distance": [1.0, 2.0]}, index=pd.Index(["1", "2"]))
    ts = ms.nearest(Source({"1": 1.0, "2": 2.0}), stations)
    assert ts is not None
    assert list(ts.stations.index) == ["1", "2"]


def test_result_can_be_interpolated():
    ts = ms.nearest(Source({"1": 1.0, "3": 3.0}), ["1", "2", "3"])
    assert ts is not None
    df = ms.interpolate(ts, ms.Point(50.2, 8.0, 100)).fetch()
    assert df is not None
    assert df["temp"].iloc[0] == pytest.approx(2.0, abs=0.1)


def test_limit_must_be_positive():
    with pytest.raises(ValueError):
        ms.nearest(Source({}), ["1"], limit=0)


@pytest.mark.parametrize("months", [0, 11])
def test_normals_need_all_months(months):
    # The absolute extremes have values in any case
    index = pd.MultiIndex.from_product(
        [["1", "2"], range(1, 13), ["dwd_monthly"]], names=["station", "time", "source"]
    )
    df = pd.DataFrame(
        {"temp": [1.0] * months + [None] * (12 - months) + [1.0] * 12, "txmx": 30.0},
        index=index,
    )
    df["temp"] = df["temp"].astype("Float64")
    stations = pd.DataFrame(
        {"latitude": 50.0, "longitude": 8.0, "elevation": 100},
        index=pd.Index(["1", "2"], name="id"),
    )
    normals = ms.TimeSeries(ms.Granularity.NORMALS, stations, df, multi_station=True)
    ts = ms.nearest(lambda ids: normals, ["1", "2"])
    assert ts is not None
    assert list(ts.stations.index) == ["2"]


@pytest.mark.parametrize("months,expected", [(0, None), (6, ["1"])])
def test_incomplete_normals_if_there_are_no_others(months, expected):
    index = pd.MultiIndex.from_product(
        [["1"], range(1, 13), ["dwd_monthly"]], names=["station", "time", "source"]
    )
    temp = pd.array([1.0] * months + [None] * (12 - months), dtype="Float64")
    df = pd.DataFrame({"temp": temp, "txmx": 30.0}, index=index)
    stations = pd.DataFrame(
        {"latitude": [50.0], "longitude": [8.0], "elevation": [100]},
        index=pd.Index(["1"], name="id"),
    )
    normals = ms.TimeSeries(ms.Granularity.NORMALS, stations, df, multi_station=True)
    ts = ms.nearest(lambda ids: normals, ["1"])
    assert (list(ts.stations.index) if ts is not None else None) == expected


def test_batches_without_a_time_series():
    assert ms.nearest(lambda ids: None, ["1", "2"]) is None
