"""
Test ms.nearby()

The code is licensed under the MIT license.
"""

import io
from unittest.mock import MagicMock, patch

import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
import pytest
import requests

import meteostat as ms
from meteostat.api import nearby as nearby_module
from meteostat.api.config import config
from meteostat.api.stations import Stations

FRANKFURT = ms.Point(50.1155, 8.6842)


@pytest.fixture(autouse=True)
def disable_cache():
    original = config.cache_enable
    config.cache_enable = False
    yield
    config.cache_enable = original


@pytest.fixture
def parquet_bytes():
    map_type = pa.map_(pa.string(), pa.string())
    table = pa.table(
        {
            "id": ["10637", "10635", "10640", "72503"],
            "name": ["Frankfurt Airport", "Kahl/Main", "Offenbach", "LaGuardia"],
            "names": pa.array(
                [[("de", "Frankfurt Flughafen"), ("es", "Fráncfort")], None, [], []],
                type=map_type,
            ),
            "country": ["DE", "DE", "DE", "US"],
            "region": ["HE", "BY", "HE", "NY"],
            "latitude": [50.05, 50.0667, 50.1, 40.7794],
            "longitude": [8.6, 9.0, 8.75, -73.88],
            "elevation": pa.array([111, 107, 98, 3], type=pa.int16()),
            "timezone": ["Europe/Berlin"] * 3 + ["America/New_York"],
            "identifiers": pa.array(
                [
                    [("wmo", "10637"), ("icao", "EDDF")],
                    None,
                    [("wmo", "10640")],
                    [("icao", "KLGA")],
                ],
                type=map_type,
            ),
        }
    )
    buffer = io.BytesIO()
    pq.write_table(table, buffer)
    return buffer.getvalue()


def _response(status: int, content: bytes = b"") -> MagicMock:
    response = MagicMock()
    response.status_code = status
    response.content = content
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(status))
    return response


@pytest.fixture
def mock_get(parquet_bytes):
    with patch(
        "meteostat.api.stations.network_service.get",
        return_value=_response(200, parquet_bytes),
    ) as get:
        yield get


class TestNearby:
    """Test ms.nearby()"""

    def test_exported(self):
        assert ms.nearby is nearby_module.nearby

    def test_nearby_sorted_and_filtered(self, mock_get):
        df = ms.nearby(FRANKFURT, radius=50000)

        mock_get.assert_called_once_with("https://data.meteostat.net/stations.parquet")
        assert list(df.index) == ["10640", "10637", "10635"]
        assert df.index.name == "id"
        assert list(df.columns) == [
            "name",
            "country",
            "region",
            "latitude",
            "longitude",
            "elevation",
            "timezone",
            "distance",
        ]
        assert df["distance"].is_monotonic_increasing
        assert (df["distance"] <= 50000).all()
        # Frankfurt Airport is ~9.4 km from the city centre
        assert df.loc["10637", "distance"] == pytest.approx(9441, abs=50)

    def test_limit(self, mock_get):
        df = ms.nearby(FRANKFURT, radius=50000, limit=1)
        assert list(df.index) == ["10640"]

    def test_no_stations_in_radius(self, mock_get):
        df = ms.nearby(ms.Point(0.0, 0.0), radius=1000)
        assert df.empty

    def test_custom_endpoint(self, mock_get):
        original = config.stations_parquet_endpoint
        config.stations_parquet_endpoint = "https://example.com/stations.parquet"
        try:
            ms.nearby(FRANKFURT)
            mock_get.assert_called_once_with("https://example.com/stations.parquet")
        finally:
            config.stations_parquet_endpoint = original

    def test_http_error_raises(self):
        with patch(
            "meteostat.api.stations.network_service.get",
            return_value=_response(503),
        ):
            with pytest.raises(requests.HTTPError):
                ms.nearby(FRANKFURT)


class TestStationsList:
    """Test ms.stations() (full station list)"""

    def test_all_columns_by_default(self, mock_get):
        df = ms.stations()

        mock_get.assert_called_once_with("https://data.meteostat.net/stations.parquet")
        assert df.index.name == "id"
        assert list(df.index) == ["10637", "10635", "10640", "72503"]
        assert list(df.columns) == [
            "name",
            "names_de",
            "names_es",
            "country",
            "region",
            "latitude",
            "longitude",
            "elevation",
            "timezone",
            "identifiers_icao",
            "identifiers_wmo",
        ]

    def test_flattened_values(self, mock_get):
        df = ms.stations()

        assert df.loc["10637", "names_de"] == "Frankfurt Flughafen"
        assert df.loc["10637", "identifiers_wmo"] == "10637"
        assert df.loc["10637", "identifiers_icao"] == "EDDF"
        assert df.loc["72503", "identifiers_icao"] == "KLGA"
        # Missing keys and missing maps become missing values
        assert pd.isna(df.loc["72503", "identifiers_wmo"])
        assert df.loc["10635", ["identifiers_icao", "identifiers_wmo"]].isna().all()
        assert pd.isna(df.loc["10640", "names_de"])

    def test_columns(self, mock_get):
        df = ms.stations(columns=["name", "identifiers_wmo"])
        assert df.index.name == "id"
        assert list(df.columns) == ["name", "identifiers_wmo"]

    def test_columns_keeps_requested_order(self, mock_get):
        df = ms.stations(columns=["latitude", "name"])
        assert list(df.columns) == ["latitude", "name"]

    def test_columns_groups(self, mock_get):
        df = ms.stations(columns=["id", "name", "identifiers"])
        assert list(df.columns) == ["name", "identifiers_icao", "identifiers_wmo"]

        df = ms.stations(columns=["names"])
        assert list(df.columns) == ["names_de", "names_es"]

    def test_unknown_column_raises(self, mock_get):
        with pytest.raises(ValueError, match="identifiers_xyz"):
            ms.stations(columns=["name", "identifiers_xyz"])

    def test_cached_and_returns_copy(self, mock_get, tmp_path):
        original_dir = config.cache_directory
        config.cache_enable = True
        config.cache_directory = str(tmp_path)
        try:
            df = ms.stations()
            df.loc["10637", "name"] = "Changed"
            assert ms.stations().loc["10637", "name"] == "Frankfurt Airport"
            # Second call (and nearby) is served from the cache
            ms.nearby(FRANKFURT)
            assert mock_get.call_count == 1
        finally:
            config.cache_enable = False
            config.cache_directory = original_dir


class TestDeprecations:
    """Stations.meta() and Stations.nearby() are deprecated for Meteostat 3"""

    def test_meta_warns(self):
        stations = Stations()
        with patch.object(stations, "query", return_value=pd.DataFrame()):
            with pytest.warns(DeprecationWarning, match=r"ms\.station\(\)"):
                stations.meta("10637")

    def test_nearby_warns(self):
        stations = Stations()
        with patch.object(stations, "query", return_value=pd.DataFrame()):
            with pytest.warns(DeprecationWarning, match=r"ms\.nearby\(\)"):
                stations.nearby(FRANKFURT)
