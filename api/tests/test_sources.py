import threading
import time
from datetime import date

import pandas as pd
import pytest

from meteostat_api.sources import Sources, StationQuery
from meteostat_api.sources.library import (
    LibraryObservationSource,
    LibraryStationSource,
    LibraryTimeSeriesSource,
    normalize,
)
from tests import data
from tests.fakes import station_source


@pytest.fixture
def stations() -> LibraryStationSource:
    source = station_source()
    source.load()
    return source


def _ids(page) -> list[str]:
    return [item.id for item in page.items]


def test_defaults():
    sources = Sources()

    assert isinstance(sources.stations, LibraryStationSource)
    assert isinstance(sources.timeseries, LibraryTimeSeriesSource)
    assert isinstance(sources.observations, LibraryObservationSource)
    assert sources.loadable() == [sources.stations]


def test_get(stations):
    station = stations.get("10637")

    assert station.name == "Frankfurt Airport"
    assert station.names["de"] == "Frankfurt Flughafen"
    assert station.names["en"] == "Frankfurt Airport"
    assert station.country == "DE"
    assert station.region == "HE"
    assert station.latitude == 50.05
    assert station.elevation == 111
    assert station.timezone == "Europe/Berlin"
    assert station.identifiers["icao"] == "EDDF"
    assert station.identifiers["wmo"] == "10637"
    assert station.distance is None


def test_get_unknown(stations):
    assert stations.get("00000") is None
    assert stations.get("") is None


def test_search_sorted_by_id(stations):
    page = stations.search(StationQuery(limit=100))

    assert page.total == 11
    assert _ids(page) == sorted(_ids(page))


@pytest.mark.parametrize(
    "query, expected",
    [
        (StationQuery(country="us"), ["72502"]),
        (StationQuery(region="ENG"), ["03772"]),
        (StationQuery(region="GB-ENG"), ["03772"]),
        (StationQuery(region="DE-ENG"), []),
        (StationQuery(wmo="10637"), ["10637"]),
        (StationQuery(icao="eddf"), ["10637"]),
        (StationQuery(q="heathrow"), ["03772"]),
        (StationQuery(q="EDDF"), ["10637"]),
        (StationQuery(q="flughafen"), ["10637"]),
        (StationQuery(q="muhlheim"), ["D3136"]),
        (StationQuery(q="offenbach", country="DE"), ["10640", "10641"]),
    ],
)
def test_search_filters(stations, query, expected):
    assert _ids(stations.search(query)) == expected


def test_search_nearby(stations):
    page = stations.search(
        StationQuery(latitude=50.11, longitude=8.68, radius=10000, limit=2)
    )

    assert page.total == 4
    assert _ids(page) == ["D1424", "10640"]
    assert page.items[0].distance == 2025
    assert page.items[0].distance < page.items[1].distance


def test_search_pagination(stations):
    page = stations.search(StationQuery(country="DE", limit=3, offset=6))

    assert page.total == 8
    assert len(page.items) == 2


def test_nearby(stations):
    nearby = stations.nearby(50.11, 8.68, 50000, 5)

    assert [s.id for s in nearby] == ["D1424", "10640", "10641", "10637", "D3136"]
    assert all(s.distance is not None for s in nearby)


def test_inventory(stations):
    inventory = stations.inventory("10637")
    keys = [(r.provider, r.parameter) for r in inventory]

    assert keys == sorted(keys)
    first = inventory[0]
    assert (first.provider, first.parameter) == ("climat", "prcp")
    assert first.start == date(1977, 7, 1)
    assert isinstance(first.completeness, int)


def test_inventory_unknown(stations):
    assert stations.inventory("00000") == []


def test_loads_on_first_use():
    source = station_source()

    assert source.get("10637") is not None


def test_reloads_when_expired():
    now = [0.0]
    loads = []

    def load():
        loads.append(now[0])
        return data.stations()

    source = LibraryStationSource(
        stations=load,
        inventory=data.inventory,
        stations_ttl=60,
        clock=lambda: now[0],
    )
    source.load()
    source.get("10637")
    assert loads == [0.0]

    now[0] = 61.0
    assert source.get("10637") is not None
    _wait_for(lambda: len(loads) == 2)
    assert loads == [0.0, 61.0]


def _wait_for(condition) -> None:
    deadline = time.monotonic() + 5
    while not condition():
        assert time.monotonic() < deadline, "timed out"
        time.sleep(0.01)


def test_first_use_waits_for_startup_load():
    started, release = threading.Event(), threading.Event()
    loads = []

    def load():
        loads.append(1)
        started.set()
        release.wait(5)
        return data.stations()

    source = LibraryStationSource(stations=load, inventory=data.inventory)
    startup = threading.Thread(target=source.load)
    startup.start()
    started.wait(5)

    results = []
    request = threading.Thread(target=lambda: results.append(source.get("10637")))
    request.start()
    release.set()
    startup.join(5)
    request.join(5)

    assert len(loads) == 1
    assert results[0] is not None


def test_waits_after_failed_reload():
    now = [0.0]
    loads = []

    def load():
        loads.append(now[0])
        if len(loads) > 1:
            raise RuntimeError("network error")
        return data.stations()

    source = LibraryStationSource(
        stations=load,
        inventory=data.inventory,
        stations_ttl=60,
        clock=lambda: now[0],
        retry_delay=300,
    )
    source.load()

    now[0] = 61.0
    source.get("10637")
    _wait_for(lambda: len(loads) == 2 and not source._reloading)

    # Requests keep getting the previous data without retrying the reload
    now[0] = 100.0
    assert source.get("10637") is not None
    time.sleep(0.05)
    assert loads == [0.0, 61.0]

    now[0] = 362.0
    source.get("10637")
    _wait_for(lambda: len(loads) == 3)


def test_normalize():
    assert normalize("  Mühlheim/Main ") == "muhlheim/main"
    assert normalize("Fráncfort") == "francfort"


def test_empty_inventory():
    source = LibraryStationSource(
        stations=data.stations, inventory=lambda: pd.DataFrame()
    )

    assert source.inventory("10637") == []
