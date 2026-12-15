"""
Test the in-memory copy of the stations DataFrame

The code is licensed under the MIT license.
"""

import pandas as pd
import pytest

import meteostat as ms
from meteostat.api import stations as stations_module

STATIONS = pd.DataFrame(
    {"name": ["Frankfurt"], "latitude": [50.05], "longitude": [8.6]},
    index=pd.Index(["10637"], name="id"),
)


@pytest.fixture(autouse=True)
def clear_memory():
    stations_module._memory.clear()
    yield
    stations_module._memory.clear()


def test_read_once_within_memory_ttl(mocker):
    reader = mocker.patch("meteostat.api.stations._read_parquet", return_value=STATIONS)
    ms.stations()
    ms.station("10637")
    ms.stations()
    assert reader.call_count == 1


def test_read_again_after_memory_ttl(mocker, monkeypatch):
    reader = mocker.patch("meteostat.api.stations._read_parquet", return_value=STATIONS)
    clock = iter([1000.0, 1000.0 + stations_module.MEMORY_TTL + 1])
    monkeypatch.setattr(stations_module, "time", lambda: next(clock))
    ms.stations()
    ms.stations()
    assert reader.call_count == 2


def test_replaced_reader_gets_its_own_data(mocker):
    mocker.patch("meteostat.api.stations._read_parquet", return_value=STATIONS)
    assert ms.station("10637") is not None
    other = STATIONS.rename(index={"10637": "10384"})
    mocker.patch("meteostat.api.stations._read_parquet", return_value=other)
    assert ms.station("10637") is None
    assert ms.station("10384") is not None


def test_no_memory_without_cache(mocker, monkeypatch):
    monkeypatch.setattr(ms.config, "cache_enable", False)
    reader = mocker.patch("meteostat.api.stations._read_parquet", return_value=STATIONS)
    ms.stations()
    ms.stations()
    assert reader.call_count == 2


def test_stations_returns_a_copy(mocker):
    mocker.patch("meteostat.api.stations._read_parquet", return_value=STATIONS)
    df = ms.stations()
    df.loc["10637", "name"] = "Changed"
    station = ms.station("10637")
    assert station is not None
    assert station.name == "Frankfurt"
