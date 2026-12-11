"""
Test the METAR cycle provider

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta, timezone
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import requests

from meteostat.api.config import config
from meteostat.providers.noaa import metar_cycle
from meteostat.typing import ProviderRequest, Station

NOW = datetime(2026, 12, 10, 7, 22)

CYCLES = {
    "07": """
2026/12/10 06:50
EDDF 100650Z AUTO 20009KT 9999 BKN004 OVC015 06/05 Q1015

2026/12/10 06:53
EDDF 100650Z COR 20009KT 9999 BKN004 OVC015 07/05 Q1015

2026/12/10 06:50
EDDM 100650Z 25005G15KT CAVOK 01/M01 Q1020

2026/12/10 06:50
ZZZZ 100650Z 25005KT CAVOK 01/M01 Q1020

2026/12/09 06:50
EDDM 090650Z 25005KT CAVOK 09/M01 Q1020
""",
    "06": """
2026/12/10 06:20
EDDF 100620Z AUTO 19010KT 7000 BKN003 BKN014 05/05 Q1015

2026/12/10 06:51
EDDF 100650Z AUTO 20009KT 9999 BKN004 OVC015 06/05 Q1015

2026/12/10 06:00
KJFK 100551Z 31008KT 10SM FEW250 M02/M09 A3030 RMK AO2 SLP263 T10221089
""",
}

STATIONS = pd.DataFrame(
    {
        "id": ["10637", "10870", "74486"],
        "elevation": [111, 448, 4],
    },
    index=pd.Index(["EDDF", "EDDM", "KJFK"], name="icao"),
)


def _response(text: str = "", status: int = 200) -> MagicMock:
    response = MagicMock()
    response.status_code = status
    response.text = text
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(status))
    return response


def _get(url: str, **_kwargs) -> MagicMock:
    for hour, content in CYCLES.items():
        if url.endswith(f"/{hour}Z.TXT"):
            return _response(content)
    return _response(status=404)


def _request(station: str) -> ProviderRequest:
    return ProviderRequest(
        station=Station(id=station),
        parameters=metar_cycle.PARAMETERS,
        start=NOW - timedelta(hours=3),
        end=NOW,
    )


@pytest.fixture(autouse=True)
def disable_cache():
    original = config.cache_enable
    config.cache_enable = False
    metar_cycle.get_latest.clear()
    yield
    metar_cycle.get_latest.clear()
    config.cache_enable = original


@pytest.fixture
def df():
    with (
        patch.object(metar_cycle.network_service, "get", side_effect=_get) as get,
        patch.object(metar_cycle, "get_stations", return_value=STATIONS),
    ):
        result = metar_cycle.get_df(NOW)
    assert get.call_count == config.metar_cycles
    return result


class TestMetarCycle:
    def test_cycle_hours(self):
        assert metar_cycle.get_cycle_hours(NOW, 3) == [7, 6, 5]
        assert metar_cycle.get_cycle_hours(datetime(2026, 12, 10, 0, 5), 2) == [0, 23]

    def test_index(self, df):
        assert list(df.index.names) == ["station", "time", "source"]
        assert set(df.index.get_level_values("source")) == {"metar"}
        assert all(dtype == "float64" for dtype in df.dtypes)

    def test_maps_icao_to_station(self, df):
        stations = set(df.index.get_level_values("station"))
        # ZZZZ is unknown
        assert stations == {"10637", "10870", "74486"}

    def test_skips_outdated_reports(self, df):
        # The cycle file still contains yesterday's report from EDDM
        times = df.xs("10870", level="station").index.get_level_values("time")
        assert times.tolist() == [datetime(2026, 12, 10, 6, 50)]

    def test_correction_replaces_report(self, df):
        eddf = df.xs("10637", level="station").droplevel("source")

        # 06:20 and 06:50; the 06:50 report is in both cycles, but corrected
        assert eddf.index.tolist() == [
            datetime(2026, 12, 10, 6, 20),
            datetime(2026, 12, 10, 6, 50),
        ]
        assert eddf.loc[datetime(2026, 12, 10, 6, 50), "temp"] == 7.0

    def test_parameters(self, df):
        row = df.loc[("10637", datetime(2026, 12, 10, 6, 20), "metar")]

        assert row["temp"] == 5.0
        assert row["rhum"] == 100
        assert row["wdir"] == 190
        assert row["wspd"] == pytest.approx(18.5, abs=0.1)
        assert row["cldc"] == 6  # Highest coverage of all layers (BKN)
        # QNH reduced to sea level with the station's elevation
        assert row["pres"] == pytest.approx(1015, abs=1)

    def test_gust(self, df):
        row = df.loc[("10870", datetime(2026, 12, 10, 6, 50), "metar")]
        assert row["wpgt"] == pytest.approx(27.8, abs=0.1)

    def test_sea_level_pressure_remark(self, df):
        row = df.loc[("74486", datetime(2026, 12, 10, 5, 51), "metar")]
        assert row["pres"] == 1026.3
        assert row["cldc"] == 2

    def test_failed_cycle_is_skipped(self):
        def get(url, **kwargs):
            if url.endswith("/07Z.TXT"):
                return _response(status=500)
            return _get(url)

        with (
            patch.object(metar_cycle.network_service, "get", side_effect=get),
            patch.object(metar_cycle, "get_stations", return_value=STATIONS),
        ):
            df = metar_cycle.get_df(NOW)

        # Only the 06Z cycle
        assert df is not None
        assert len(df) == 3

    def test_all_cycles_failed(self):
        with patch.object(
            metar_cycle.network_service, "get", return_value=_response(status=500)
        ):
            assert metar_cycle.get_df(NOW) is None

    def test_no_known_stations(self):
        with (
            patch.object(metar_cycle.network_service, "get", side_effect=_get),
            patch.object(metar_cycle, "get_stations", return_value=STATIONS.iloc[0:0]),
        ):
            assert metar_cycle.get_df(NOW) is None

    def test_cycle_without_reports(self):
        with patch.object(
            metar_cycle.network_service, "get", return_value=_response("\n")
        ):
            assert metar_cycle.get_cycle("https://example.com/00Z.TXT") is None

    def test_parse_cycle_skips_invalid_timestamps(self):
        content = "not a date\nEDDF 100650Z CAVOK 06/05 Q1015\n2026/12/10 06:50\nEDDM\n"
        assert list(metar_cycle.parse_cycle(content)) == [
            (datetime(2026, 12, 10, 6, 50), "EDDM")
        ]

    def test_parse_metar_previous_month(self):
        # The 30th, issued on the 1st, is in the previous month
        report = metar_cycle.parse_metar(
            "EDDF 302350Z CAVOK 06/05 Q1015", datetime(2026, 12, 1, 0, 5)
        )
        assert report is not None
        assert report.time == datetime(2026, 11, 30, 23, 50)

    def test_parse_metar_without_valid_date(self):
        # December 31st is too far ahead, November 31st doesn't exist
        assert (
            metar_cycle.parse_metar(
                "EDDF 312350Z CAVOK 06/05 Q1015", datetime(2026, 12, 1, 0, 5)
            )
            is None
        )

    def test_parse_metar_parser_error(self):
        with patch.object(
            metar_cycle.Metar, "Metar", side_effect=metar_cycle.Metar.ParserError()
        ):
            assert metar_cycle.parse_metar("EDDF", datetime(2026, 12, 10, 7)) is None

    def test_map_report_invalid(self):
        assert metar_cycle.map_report("@@@@", datetime(2026, 12, 10, 7)) is None

    def test_utcnow(self):
        now = metar_cycle._utcnow()
        assert now.tzinfo is None
        assert abs(datetime.now(timezone.utc).replace(tzinfo=None) - now) < timedelta(
            seconds=5
        )

    def test_fetch_station(self):
        with (
            patch.object(metar_cycle.network_service, "get", side_effect=_get) as get,
            patch.object(metar_cycle, "get_stations", return_value=STATIONS),
            patch.object(metar_cycle, "_utcnow", return_value=NOW),
        ):
            df = metar_cycle.fetch(_request("10870"))
            other = metar_cycle.fetch(_request("10637"))
            unknown = metar_cycle.fetch(_request("XXXXX"))

        # The cycle files are loaded once for all stations
        assert get.call_count == config.metar_cycles
        assert df is not None and other is not None
        assert list(df.index.names) == ["time", "source"]
        assert unknown is None

    def test_fetch_without_reports(self):
        with (
            patch.object(
                metar_cycle.network_service, "get", return_value=_response(status=404)
            ),
            patch.object(metar_cycle, "_utcnow", return_value=NOW),
        ):
            assert metar_cycle.fetch(_request("10870")) is None

    def test_get_stations(self):
        meta = pd.DataFrame(
            {
                "identifiers_icao": ["eddf", None, "EDDF", "EDDM"],
                "elevation": [111, 50, 112, 448],
            },
            index=pd.Index(["10637", "10000", "D1424", "10870"], name="id"),
        )
        with patch.object(metar_cycle, "stations", return_value=meta):
            result = metar_cycle.get_stations()

        # Upper case; the first station (by ID) wins for duplicate ICAO codes
        assert result.loc["EDDF", "id"] == "10637"
        assert result.loc["EDDM", "elevation"] == 448
        assert len(result) == 2
