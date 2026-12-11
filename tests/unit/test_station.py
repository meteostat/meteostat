"""
Test station() meta data lookup via JSON endpoint

The code is licensed under the MIT license.
"""

from unittest.mock import MagicMock, patch

import pytest
import requests

import meteostat as ms
from meteostat.api import station as station_module
from meteostat.api.config import config
from meteostat.typing import Station

SAMPLE = {
    "id": "10637",
    "name": {
        "de": "Frankfurt Flughafen",
        "en": "Frankfurt Airport",
    },
    "country": "DE",
    "region": "HE",
    "identifiers": {"wmo": "10637", "icao": "EDDF"},
    "location": {"latitude": 50.05, "longitude": 8.6, "elevation": 111},
    "timezone": "Europe/Berlin",
}


def _response(status: int, payload=None) -> MagicMock:
    response = MagicMock()
    response.status_code = status
    response.json.return_value = payload
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(status))
    return response


@pytest.fixture(autouse=True)
def disable_cache():
    original = config.cache_enable
    config.cache_enable = False
    yield
    config.cache_enable = original


class TestStation:
    """Test ms.station()"""

    def test_exported(self):
        assert ms.station is station_module.station

    def test_valid_station(self):
        with patch.object(
            station_module.network_service, "get", return_value=_response(200, SAMPLE)
        ) as get:
            result = ms.station("10637")

        get.assert_called_once_with("https://data.meteostat.net/stations/10637.json")
        assert result == Station(
            id="10637",
            name="Frankfurt Airport",
            country="DE",
            region="HE",
            identifiers={"wmo": "10637", "icao": "EDDF"},
            latitude=50.05,
            longitude=8.6,
            elevation=111,
            timezone="Europe/Berlin",
        )

    def test_name_fallback(self):
        payload = {**SAMPLE, "name": {"de": "Frankfurt Flughafen"}}
        with patch.object(
            station_module.network_service, "get", return_value=_response(200, payload)
        ):
            assert ms.station("10637").name == "Frankfurt Flughafen"

    @pytest.mark.parametrize(
        "name, expected",
        [("Frankfurt", "Frankfurt"), ({}, None), (None, None)],
    )
    def test_name_formats(self, name, expected):
        payload = {**SAMPLE, "name": name}
        with patch.object(
            station_module.network_service, "get", return_value=_response(200, payload)
        ):
            assert ms.station("10637").name == expected

    def test_not_found_returns_none(self):
        with patch.object(
            station_module.network_service, "get", return_value=_response(404)
        ):
            assert ms.station("XXXXX") is None

    def test_empty_id_returns_none(self):
        with patch.object(station_module.network_service, "get") as get:
            assert ms.station("") is None
            get.assert_not_called()

    def test_server_error_raises(self):
        with patch.object(
            station_module.network_service, "get", return_value=_response(500)
        ):
            with pytest.raises(requests.HTTPError):
                ms.station("10637")

    def test_custom_endpoint(self):
        original = config.station_endpoint
        config.station_endpoint = "https://example.com/{station}.json"
        try:
            with patch.object(
                station_module.network_service,
                "get",
                return_value=_response(200, SAMPLE),
            ) as get:
                ms.station("10637")
            get.assert_called_once_with("https://example.com/10637.json")
        finally:
            config.station_endpoint = original
