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
            rows, orient="index", columns=["distance", "elevation"]
        )

    def inventory(ids):
        rows = {
            (k, stations[k][4], "temp"): [pd.Timestamp(stations[k][3], 12, 31)]
            for k in ids
        }
        df = pd.DataFrame.from_dict(rows, orient="index", columns=["end"])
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


def test_prefers_a_long_active_record_at_a_similar_elevation():
    assert _id() == "AIRPO"


def test_elevation_is_optional():
    assert _id(ms.Point(47.27, 11.39)) == "PEAK0"


def test_exclude():
    assert _id(exclude="AIRPO") is None


def test_radius():
    assert _id(radius=3500) is None
    assert _id(radius=0) is None


def test_distance_makes_up_for_years(stations):
    # 20 more years are worth 40 km
    stations["AIRPO"] = (4000, 579, LAST - 49, LAST, "ghcnd")
    stations["FAR00"] = (50000, 577, LAST - 69, LAST, "ghcnd")
    assert _id() == "AIRPO"
    stations["FAR00"] = (40000, 577, LAST - 69, LAST, "ghcnd")
    assert _id() == "FAR00"


def test_very_long_records_are_no_advantage(stations):
    stations["AIRPO"] = (4000, 579, LAST - 87, LAST, "ghcnd")
    stations["FAR00"] = (23000, 577, 1900, LAST, "ghcnd")
    assert _id() == "AIRPO"


def test_needs_the_current_reference_period(stations):
    stations["AIRPO"] = (4000, 579, 1998, LAST, "ghcnd")
    assert _id() is None
