"""
Test reading and downloading the stations files

The code is licensed under the MIT license.
"""

from unittest.mock import MagicMock

import pandas as pd
import pytest

import meteostat as ms
from meteostat.api import stations as stations_module


@pytest.fixture(autouse=True)
def cache_dir(tmp_path, monkeypatch):
    """Use a temporary cache directory"""
    monkeypatch.setattr(ms.config, "cache_directory", str(tmp_path))
    monkeypatch.setattr(ms.config, "cache_enable", False)
    return tmp_path


def test_parquet_without_map_columns(mocker):
    df = pd.DataFrame({"id": ["10637"], "country": ["DE"]})
    mocker.patch.object(stations_module.network_service, "get_parquet", return_value=df)

    result = stations_module._read_parquet("https://example.com/stations.parquet")

    assert list(result.columns) == ["country"]
    assert result.index.name == "id"


def test_download_database_file(cache_dir, monkeypatch, mocker):
    filepath = cache_dir / "stations.db"
    monkeypatch.setattr(ms.config, "stations_db_file", str(filepath))
    response = MagicMock()
    response.iter_content.return_value = [b"SQLite ", b"data"]
    mocker.patch.object(stations_module.Stations, "_fetch_file", return_value=response)

    path = stations_module.Stations()._get_file_path()

    assert path == str(filepath)
    assert filepath.read_bytes() == b"SQLite data"
