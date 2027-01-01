"""
Test ms.nearby()

The code is licensed under the MIT license.
"""

import io
import math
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
        # Same columns as ms.stations(), plus distance
        assert list(df.columns) == [*ms.stations().columns, "distance"]
        assert "names_de" in df.columns
        assert "identifiers_icao" in df.columns
        assert df.loc["10637", "identifiers_icao"] == "EDDF"
        assert df["distance"].is_monotonic_increasing
        assert (df["distance"] <= 50000).all()
        # Frankfurt Airport is ~9.4 km from the city centre
        assert df.loc["10637", "distance"] == pytest.approx(9441, abs=50)

    def test_limit(self, mock_get):
        df = ms.nearby(FRANKFURT, radius=50000, limit=1)
        assert list(df.index) == ["10640"]

    @pytest.mark.parametrize(
        ("kwargs", "match"),
        [
            ({"limit": -1}, "Limit must not be negative"),
            ({"radius": -1}, "Radius must not be negative"),
            ({"radius": math.nan}, "Radius must not be negative"),
        ],
    )
    def test_negative_radius_or_limit_rejected(self, kwargs, match):
        # A negative limit must not reach DataFrame.head(), where it would
        # silently drop stations from the end instead of limiting the result
        with pytest.raises(ValueError, match=match):
            ms.nearby(FRANKFURT, **kwargs)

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
    """Stations.meta(), Stations.nearby() and Stations.query() are deprecated for Meteostat 3"""

    def test_meta_warns(self):
        stations = Stations()
        with patch.object(stations, "_query", return_value=pd.DataFrame()):
            with pytest.warns(DeprecationWarning, match=r"ms\.station\(\)"):
                stations.meta("10637")

    def test_nearby_warns(self):
        stations = Stations()
        with patch.object(stations, "_query", return_value=pd.DataFrame()):
            with pytest.warns(DeprecationWarning, match=r"ms\.nearby\(\)"):
                stations.nearby(FRANKFURT)

    def test_query_warns(self):
        stations = Stations()
        with patch.object(stations, "_query", return_value=pd.DataFrame()):
            with pytest.warns(DeprecationWarning, match=r"ms\.stations\(\)"):
                stations.query("SELECT id FROM stations")

    def test_deprecated_methods_warn_once(self):
        """meta() runs SQL internally but must not also warn about query()"""
        stations = Stations()
        with patch.object(stations, "_query", return_value=pd.DataFrame()):
            with pytest.warns(DeprecationWarning) as record:
                stations.meta("10637")
        assert len(record) == 1


@pytest.fixture
def valley(monkeypatch):
    df = pd.DataFrame(
        {
            "latitude": [50.1, 50.05, 50.3, 50.5],
            "longitude": [8.0, 8.0, 8.0, 8.0],
            "elevation": pd.array([800, None, 150, 160], dtype="Int64"),
        },
        index=pd.Index(["SUMMIT", "UNKNOWN", "VALLEY", "FAR"], name="id"),
    )
    monkeypatch.setattr(nearby_module, "stations", df.copy)


def test_elevation_weight(valley):
    point = ms.Point(50.0, 8.0, 160)
    by_distance = ["UNKNOWN", "SUMMIT", "VALLEY", "FAR"]

    assert list(ms.nearby(point, 100000).index) == by_distance
    weighted = ms.nearby(point, 100000, elevation_weight=300)
    assert list(weighted.index) == ["VALLEY", "FAR", "SUMMIT", "UNKNOWN"]
    # The distance and the radius stay horizontal
    assert weighted["distance"].loc["SUMMIT"] == pytest.approx(11119, abs=5)
    assert list(ms.nearby(point, 100000, 1, elevation_weight=300).index) == ["VALLEY"]
    # A station at the point comes first, whatever its elevation
    summit = ms.Point(50.1, 8.0, 160)
    assert ms.nearby(summit, 100000, elevation_weight=300).index[0] == "SUMMIT"
    # Without an elevation of the point, there's no difference
    point = ms.Point(50.0, 8.0)
    assert list(ms.nearby(point, 100000, elevation_weight=300).index) == by_distance


@pytest.mark.parametrize("weight", [-1, float("nan")])
def test_invalid_elevation_weight(weight):
    with pytest.raises(ValueError, match="Elevation weight"):
        ms.nearby(FRANKFURT, elevation_weight=weight)
