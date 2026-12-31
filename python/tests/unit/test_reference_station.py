"""
Test ms.reference_station()

The code is licensed under the MIT license.
"""

from datetime import datetime
from importlib import import_module

import pandas as pd
import pytest

import meteostat as ms

module = import_module("meteostat.api.reference_station")

LAST = datetime.now().year - 1
POINT = ms.Point(47.27, 11.39, 577)
# ID: distance (m), elevation (m), first and last year, provider
STATIONS = {
    "CLOSE": (1000, 580, 2010, LAST, "dwd_daily"),
    "GONE0": (2000, 580, 1900, LAST - 3, "dwd_daily"),
    "MODEL": (3000, 580, 1900, LAST, "dwd_mosmix"),
    "AIRPO": (4000, 579, 1951, LAST, "ghcnd"),
    "PEAK0": (8000, 2247, 1900, LAST, "dwd_daily"),
}


@pytest.fixture
def stations():
    return dict(STATIONS)


@pytest.fixture(autouse=True)
def mocks(mocker, stations):
    def nearby(point, radius, limit):
        rows = {k: v[:2] for k, v in stations.items() if v[0] <= radius}
        return pd.DataFrame.from_dict(
            rows, orient="index", columns=pd.Index(["distance", "elevation"])
        )

    def inventory(ids):
        rows = {
            (k, stations[k][4], "temp"): [
                pd.Timestamp(stations[k][2], 1, 1),
                pd.Timestamp(stations[k][3], 12, 31),
            ]
            for k in ids
        }
        df = pd.DataFrame.from_dict(
            rows, orient="index", columns=pd.Index(["start", "end"])
        )
        df.index = pd.MultiIndex.from_tuples(
            df.index, names=["station", "provider", "parameter"]
        )
        return ms.Inventory(df)

    def annual(ids, start, parameters, model):
        assert model is False
        frames = {
            k: pd.DataFrame(
                {"temp": 10.0},
                index=pd.to_datetime(
                    [
                        f"{y}-01-01"
                        for y in range(max(start, stations[k][2]), stations[k][3] + 1)
                    ]
                ).rename("time"),
            )
            for k in ids
        }
        df = pd.concat(frames, names=["station"])
        ts = mocker.Mock()
        ts.fetch.return_value = df
        return ts

    mocker.patch.object(module, "nearby", nearby)
    mocker.patch.object(module, "inventory", inventory)
    mocker.patch.object(module, "annual", annual)
    mocker.patch.object(module, "station", lambda station_id: ms.Station(station_id))


def _id(point=POINT, **options):
    station = ms.reference_station(point, **options)
    return station.id if station else None


def test_needs_a_long_active_record_at_a_similar_elevation():
    assert _id() == "AIRPO"


def test_elevation_is_optional(stations):
    stations["PEAK0"] = (3500, 2247, 1900, LAST, "dwd_daily")
    assert _id() == "AIRPO"
    assert _id(ms.Point(47.27, 11.39)) == "PEAK0"


def test_exclude():
    assert _id(exclude="AIRPO") is None


def test_radius():
    assert _id(radius=3500) is None
    assert _id(radius=0) is None


def test_prefers_the_closest_station(stations):
    # Longer records are no advantage
    stations["AIRPO"] = (4000, 579, LAST - 34, LAST, "ghcnd")
    stations["FAR00"] = (9000, 577, 1900, LAST, "ghcnd")
    assert _id() == "AIRPO"


def test_elevation_counts_as_distance(stations):
    stations["HILL0"] = (3500, 777, 1951, LAST, "ghcnd")
    assert _id() == "AIRPO"


def test_many_new_stations_nearby(stations):
    for i in range(20):
        stations[f"NEW{i:02}"] = (100 * i, 577, 2005, LAST, "dwd_daily")
    assert _id() == "AIRPO"


def test_needs_the_current_reference_period(stations):
    stations["AIRPO"] = (4000, 579, 1998, LAST, "ghcnd")
    assert _id() is None
