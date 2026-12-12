"""
Test station() and parse_station() meta data lookup via the stations Parquet file

The code is licensed under the MIT license.
"""

from typing import List, cast

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.api import station as station_module
from meteostat.typing import Station
from meteostat.utils.parsers import _parse_stations, parse_station

# Shaped like the output of meteostat.api.stations._read_parquet
STATIONS = pd.DataFrame(
    {
        "name": ["Frankfurt Airport", None],
        "names_de": ["Frankfurt Flughafen", None],
        "country": ["DE", "DE"],
        "region": ["HE", None],
        "latitude": [50.05, 50.1],
        "longitude": [8.6, 8.7],
        "elevation": pd.array([111, 120], dtype="int16"),
        "timezone": ["Europe/Berlin", "Europe/Berlin"],
        "identifiers_icao": ["EDDF", np.nan],
        "identifiers_wmo": ["10637", np.nan],
    },
    index=pd.Index(["10637", "D1424"], name="id"),
)


@pytest.fixture(autouse=True)
def read_parquet(mocker):
    return mocker.patch("meteostat.api.stations._read_parquet", return_value=STATIONS)


def _station(station_id: str) -> Station:
    result = ms.station(station_id)
    assert result is not None
    return result


class TestStation:
    """Test ms.station()"""

    def test_exported(self):
        assert ms.station is station_module.station

    def test_valid_station(self):
        result = _station("10637")

        assert result == Station(
            id="10637",
            name="Frankfurt Airport",
            country="DE",
            region="HE",
            identifiers={"icao": "EDDF", "wmo": "10637"},
            latitude=50.05,
            longitude=8.6,
            elevation=111,
            timezone="Europe/Berlin",
        )
        assert type(result.elevation) is int
        assert type(result.latitude) is float

    def test_missing_values(self):
        result = _station("D1424")

        assert result.name is None
        assert result.region is None
        assert result.identifiers == {}

    def test_strips_whitespace(self):
        assert _station(" 10637 ").id == "10637"

    def test_not_found_returns_none(self):
        assert ms.station("XXXXX") is None

    def test_empty_id_returns_none(self, read_parquet):
        assert ms.station("") is None
        read_parquet.assert_not_called()


class TestParseStation:
    """Test resolving station IDs to meta data"""

    def test_single_id(self):
        assert parse_station("10637") == ms.station("10637")

    def test_unknown_id_raises(self):
        with pytest.raises(ValueError, match='"XXXXX"'):
            parse_station(["10637", "XXXXX"])

    def test_list_reads_file_once(self, read_parquet):
        result = _parse_stations(["10637", "D1424", "10637"])

        assert [s.id for s in result] == ["10637", "D1424", "10637"]
        read_parquet.assert_called_once()

    def test_dataframe_uses_index(self, read_parquet):
        result = cast(List[Station], parse_station(STATIONS[["name"]]))

        assert [s.id for s in result] == ["10637", "D1424"]
        assert result[0].identifiers["icao"] == "EDDF"
        read_parquet.assert_called_once()

    def test_mixed_input_keeps_order(self, read_parquet):
        point = ms.Point(50.0, 8.0)
        custom = Station(id="custom")

        result = _parse_stations([point, "10637", custom, point])

        assert [s.id for s in result] == ["$0001", "10637", "custom", "$0002"]

    def test_no_ids_skips_file(self, read_parquet):
        parse_station([ms.Point(50.0, 8.0)])
        read_parquet.assert_not_called()
