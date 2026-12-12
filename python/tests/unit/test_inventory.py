"""
Test ms.inventory() based on the inventory Parquet file

The code is licensed under the MIT license.
"""

from datetime import date
from io import BytesIO
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import requests

import meteostat as ms
from meteostat.api import inventory as inventory_module
from meteostat.api.config import config

ROWS = [
    ("10637", "hourly", "temp", "1934-05-01", "2026-12-08", 98),
    ("10637", "hourly", "prcp", "1949-01-01", "2026-12-08", 80),
    ("10637", "dwd_hourly", "temp", "1949-01-01", "2026-12-07", 100),
    ("72503", "hourly", "temp", "1973-01-01", "2026-12-08", 95),
    ("72503", "monthly", "tavg", "1948-01-01", "2026-11-01", None),
]


def _parquet_bytes() -> bytes:
    df = pd.DataFrame(
        ROWS,
        columns=pd.Index(
            ["station", "provider", "parameter", "start", "end", "completeness"]
        ),
    )
    df["start"] = pd.to_datetime(df["start"]).dt.date
    df["end"] = pd.to_datetime(df["end"]).dt.date
    df["completeness"] = df["completeness"].astype("UInt8")
    buffer = BytesIO()
    df.to_parquet(buffer, engine="pyarrow", index=False)
    return buffer.getvalue()


def _response(status: int, content: bytes = b"") -> MagicMock:
    response = MagicMock()
    response.status_code = status
    response.content = content
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(status))
    return response


@pytest.fixture(autouse=True)
def disable_cache():
    original = config.cache_enable
    config.cache_enable = False
    yield
    config.cache_enable = original


@pytest.fixture
def mock_get():
    with patch.object(
        inventory_module.network_service,
        "get",
        return_value=_response(200, _parquet_bytes()),
    ) as get:
        yield get


class TestInventory:
    """Test ms.inventory()"""

    def test_exported(self):
        assert ms.inventory is inventory_module.inventory

    def test_all_stations(self, mock_get):
        inventory = ms.inventory()
        assert inventory.df is not None

        mock_get.assert_called_once_with("https://data.meteostat.net/inventory.parquet")
        assert isinstance(inventory, ms.Inventory)
        assert len(inventory.df) == len(ROWS)
        assert list(inventory.df.index.names) == ["station", "provider", "parameter"]
        assert list(inventory.df.columns) == ["start", "end", "completeness"]
        assert inventory.df["start"].dtype == "datetime64[ns]"

    def test_single_station(self, mock_get):
        inventory = ms.inventory("10637")
        assert inventory.df is not None

        assert len(inventory.df) == 3
        assert inventory.start == date(1934, 5, 1)
        assert inventory.end == date(2026, 12, 8)
        assert sorted(inventory.parameters) == [ms.Parameter.PRCP, ms.Parameter.TEMP]

    def test_multiple_stations(self, mock_get):
        inventory = ms.inventory(["10637", "72503"])
        assert inventory.df is not None
        assert len(inventory.df) == len(ROWS)

    def test_providers(self, mock_get):
        inventory = ms.inventory(providers=[ms.Provider.HOURLY])
        assert inventory.df is not None
        assert set(inventory.df.index.get_level_values("provider")) == {"hourly"}
        assert len(inventory.df) == 3

    def test_station_and_providers(self, mock_get):
        inventory = ms.inventory("10637", providers=[ms.Provider.DWD_HOURLY])
        assert inventory.df is not None
        assert len(inventory.df) == 1
        assert inventory.end == date(2026, 12, 7)

    @pytest.mark.parametrize("value", [None, float("nan"), pd.NaT])
    def test_missing_date(self, value):
        assert inventory_module._to_date(value) is None

    def test_unknown_station(self, mock_get):
        inventory = ms.inventory("XXXXX")
        assert inventory.df is None
        assert inventory.start is None
        assert inventory.end is None
        assert inventory.parameters == []

    def test_custom_endpoint(self, mock_get, monkeypatch):
        monkeypatch.setattr(
            config, "inventory_parquet_endpoint", "https://example.com/inv.parquet"
        )
        ms.inventory()
        mock_get.assert_called_once_with("https://example.com/inv.parquet")

    def test_http_error_raises(self):
        with patch.object(
            inventory_module.network_service, "get", return_value=_response(500)
        ):
            with pytest.raises(requests.HTTPError):
                ms.inventory()


class TestInventoryDates:
    """Inventory dates from the deprecated SQLite database are strings"""

    def test_string_dates(self):
        df = pd.DataFrame(
            {"start": ["1931-01-01", "1949-01-01"], "end": ["2025-01-01", "2024-12-31"]}
        )
        inventory = ms.Inventory(df)
        assert inventory.start == date(1931, 1, 1)
        assert inventory.end == date(2025, 1, 1)
