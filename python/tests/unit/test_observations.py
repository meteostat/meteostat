"""
Test Meteostat's real-time observations provider

The code is licensed under the MIT license.
"""

from datetime import datetime
from io import BytesIO
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import requests

from meteostat.api.config import config
from meteostat.providers.meteostat import observations
from meteostat.typing import ProviderRequest, Station

ROWS = [
    # station, time, source, temp, rhum, prcp, wspd, coco
    ("10637", "2026-12-09 17:50", "metar", 4.0, 93, None, 13.0, None),
    ("10637", "2026-12-09 18:00", "dwd_poi", 3.8, 95, 0.7, 15.0, 8),
    ("10637", "2026-12-09 18:20", "metar", 4.0, 93, None, 16.7, None),
    ("10637", "2026-12-09 18:50", "metar", 4.5, None, None, 9.3, None),
    ("10637", "2026-12-09 19:00", "dwd_poi", 4.1, 95, 0.0, None, 7),
    ("10637", "2026-12-09 19:20", "metar", 4.2, 92, None, 11.1, None),
    ("10635", "2026-12-09 19:00", "metar", 1.0, 80, None, 5.0, None),
]

COLUMNS = ["station", "time", "source", "temp", "rhum", "prcp", "wspd", "coco"]


def _parquet_bytes(rows=ROWS) -> bytes:
    df = pd.DataFrame(rows, columns=pd.Index(COLUMNS))
    df["time"] = pd.to_datetime(df["time"])
    df["rhum"] = df["rhum"].astype("UInt8")
    df["coco"] = df["coco"].astype("UInt8")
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
    observations._get_df.cache_clear()
    yield
    observations._get_df.cache_clear()
    config.cache_enable = original


@pytest.fixture
def mock_get():
    with patch.object(
        observations.network_service,
        "get",
        return_value=_response(200, _parquet_bytes()),
    ) as get:
        yield get


def _fetch(station: str = "10637") -> pd.DataFrame:
    df = observations.fetch(
        ProviderRequest(
            station=Station(id=station),
            parameters=[],
            start=datetime(2026, 12, 9),
            end=datetime(2026, 12, 9, 23),
        )
    )
    assert df is not None
    return df


class TestFetch:
    def test_index(self, mock_get):
        df = _fetch()

        mock_get.assert_called_once_with(
            "https://data.meteostat.net/observations.parquet"
        )
        assert list(df.index.names) == ["time", "source"]
        assert list(df.columns) == ["temp", "rhum", "prcp", "wspd", "coco"]
        assert all(dtype == "float64" for dtype in df.dtypes)

    def test_assigns_next_full_hour(self, mock_get):
        metar = _fetch().xs("metar", level="source")

        # 17:50 -> 18:00, 18:20 + 18:50 -> 19:00, 19:20 -> 20:00
        assert metar.index.tolist() == [
            datetime(2026, 12, 9, 18),
            datetime(2026, 12, 9, 19),
            datetime(2026, 12, 9, 20),
        ]

    def test_latest_non_missing_value_per_column(self, mock_get):
        row = _fetch().loc[(datetime(2026, 12, 9, 19), "metar")]

        assert row["temp"] == 4.5  # 18:50
        assert row["wspd"] == 9.3  # 18:50
        assert row["rhum"] == 93  # 18:20, as 18:50 is missing

    def test_sources_are_kept_apart(self, mock_get):
        assert _fetch().loc[(datetime(2026, 12, 9, 19), "dwd_poi"), "temp"] == 4.1

    def test_station_without_observations(self, mock_get):
        assert (
            observations.fetch(
                ProviderRequest(
                    station=Station(id="XXXXX"), parameters=[], start=None, end=None
                )
            )
            is None
        )

    def test_http_error_raises(self):
        # The data service logs provider errors and skips the provider
        with patch.object(
            observations.network_service, "get", return_value=_response(500)
        ):
            with pytest.raises(requests.HTTPError):
                _fetch()

    def test_loads_file_once_for_many_stations(self, mock_get):
        for station in ["10637", "10635", "10637"]:
            _fetch(station)

        mock_get.assert_called_once()

    def test_reloads_after_ttl(self, mock_get):
        with patch(
            "meteostat.providers.meteostat.observations.time.monotonic",
            return_value=1000.0,
        ):
            _fetch()
        with patch(
            "meteostat.providers.meteostat.observations.time.monotonic",
            return_value=1000.0 + config.observations_ttl,
        ):
            _fetch()

        assert mock_get.call_count == 2

    def test_shared_file_is_not_modified(self, mock_get):
        df = _fetch()
        df["temp"] = 0.0

        assert (_fetch()["temp"] != 0.0).all()

    def test_ttl_zero_always_reloads(self, mock_get):
        original = config.observations_ttl
        config.observations_ttl = 0
        try:
            _fetch()
            _fetch()
        finally:
            config.observations_ttl = original

        assert mock_get.call_count == 2
