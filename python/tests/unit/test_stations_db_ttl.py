"""
Test expiry of the stations database file

The code is licensed under the MIT license.
"""

import os
from time import time

import pytest

import meteostat as ms
from meteostat.api.stations import stations
from meteostat.enumerations import TTL


@pytest.fixture
def db_file(tmp_path, monkeypatch):
    """A stations database which was downloaded two weeks ago"""
    path = tmp_path / "stations.db"
    path.write_bytes(b"old")
    written = time() - 2 * TTL.WEEK
    os.utime(path, (written, written))
    monkeypatch.setattr(ms.config, "stations_db_file", str(path))
    monkeypatch.setattr(ms.config, "cache_directory", str(tmp_path / "cache"))
    return path


def test_stations_db_ttl_ignores_cache_ttl(db_file, monkeypatch, mocker):
    # stations_db_ttl may exceed config.cache_ttl
    monkeypatch.setattr(ms.config, "stations_db_ttl", TTL.MONTH)
    monkeypatch.setattr(ms.config, "cache_ttl", TTL.DAY)
    fetch = mocker.patch.object(stations, "_fetch_file")

    assert stations._get_file_path() == str(db_file)
    fetch.assert_not_called()


def test_stale_stations_db_is_downloaded(db_file, monkeypatch, mocker):
    monkeypatch.setattr(ms.config, "stations_db_ttl", TTL.WEEK)
    response = mocker.Mock()
    response.iter_content.return_value = [b"new"]
    mocker.patch.object(stations, "_fetch_file", return_value=response)

    assert stations._get_file_path() == str(db_file)
    assert db_file.read_bytes() == b"new"
