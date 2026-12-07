"""
Test that providers return data in Meteostat's units

Meteostat stores °C, mm, cm (snow depth), km/h, hPa, m (visibility),
minutes and oktas. These tests feed providers with raw data in the units of
the source and check the converted values. They run offline.

The code is licensed under the MIT license.
"""

import gzip
from datetime import datetime

import pytest

import meteostat as ms
from meteostat.enumerations import Parameter
from meteostat.providers.gsa import synop
from meteostat.providers.noaa import isd_lite
from meteostat.providers.noaa.metar import map_data


@pytest.fixture(autouse=True)
def no_cache(monkeypatch):
    monkeypatch.setattr(ms.config, "cache_enable", False)


class TestMetarUnits:
    """python-metar returns values in the units of the report unless asked otherwise"""

    def test_knots_and_hectopascals(self):
        data = map_data("EDDF 071150Z 27015G28KT 9999 FEW030 05/01 Q1012")

        assert data is not None
        assert data[Parameter.TEMP] == 5
        assert data[Parameter.WSPD] == pytest.approx(27.8, abs=0.05)  # 15 kt
        assert data[Parameter.WPGT] == pytest.approx(51.9, abs=0.05)  # 28 kt
        assert data[Parameter.PRES] == 1012
        assert data[Parameter.VSBY] == 10000

    def test_meters_per_second(self):
        data = map_data("UUEE 071200Z 27007MPS 9999 BKN020 M05/M08 Q1012")

        assert data is not None
        assert data[Parameter.WSPD] == pytest.approx(25.2, abs=0.05)  # 7 m/s

    def test_us_units(self):
        data = map_data(
            "KJFK 071151Z 27015KT 3SM -RA BKN020 OVC035 05/01 A2992 "
            "RMK AO2 SLP132 P0012 4/006 T00500011"
        )

        assert data is not None
        assert data[Parameter.PRES] == pytest.approx(1013.2, abs=0.05)  # 29.92 inHg
        assert data[Parameter.VSBY] == pytest.approx(4828, abs=1)  # 3 statute miles
        assert data[Parameter.PRCP] == pytest.approx(3.05, abs=0.01)  # 0.12 in
        assert data[Parameter.SNWD] == pytest.approx(15.24, abs=0.01)  # 6 in


class FakeResponse:
    status_code = 200

    def __init__(self, data: dict):
        self._data = data

    def json(self) -> dict:
        return self._data


class TestGsaSynopPrecipitation:
    """RRR is the precipitation total of the period tr (SYNOP code table 4019)"""

    def test_only_one_hour_totals(self, monkeypatch):
        timestamps = [f"2026-10-22T0{hour}:00+00:00" for hour in range(4)]
        response = {
            "timestamps": timestamps,
            "features": [
                {
                    "properties": {
                        "parameters": {
                            # 12-hour total, no report, one-hour total, 6-hour total
                            "RRR": {"data": [7.0, -1.0, 0.4, 4.0]},
                            "tr": {"data": [2, None, 5, 1]},
                        }
                    }
                }
            ],
        }
        monkeypatch.setattr(
            synop.network_service, "get", lambda *args, **kwargs: FakeResponse(response)
        )

        df = synop.fetch(
            ms.typing.ProviderRequest(
                station=ms.Station(
                    id="11035", elevation=198, identifiers={"wmo": "11035"}
                ),
                start=datetime(2026, 10, 22, 0),
                end=datetime(2026, 10, 22, 3),
                parameters=[Parameter.PRCP],
            )
        )

        assert df is not None
        assert "tr" not in df.columns
        assert df[Parameter.PRCP].tolist()[2] == 0.4
        assert df[Parameter.PRCP].isna().tolist() == [True, True, False, True]


class TestIsdLiteUnits:
    """ISD-Lite stores tenths of °C, hPa, m/s and mm; trace precipitation is -1"""

    def test_conversions(self, tmp_path, monkeypatch):
        rows = [
            # year, month, day, hour, temp, dew point, pressure, wdir, wspd, sky, prcp 1h, prcp 6h
            (2024, 10, 20, 0, 128, 110, 10234, 80, 21, 8, 5, -9999),
            (2024, 10, 20, 1, 125, 110, 10233, 80, 21, 8, -1, -9999),
            (2024, 10, 20, 2, 120, 110, 10232, 80, 21, 8, 0, -9999),
        ]
        lines = ["%4d %02d %02d %02d%6d%6d%6d%6d%6d%6d%6d%6d" % row for row in rows]
        (tmp_path / "2024").mkdir()
        with gzip.open(tmp_path / "2024" / "106370-99999-2024.gz", "wt") as file:
            file.write("\n".join(lines) + "\n")
        monkeypatch.setattr(isd_lite, "ISD_LITE_ENDPOINT", f"{tmp_path}/")

        df = isd_lite.get_df("106370", "99999", 2024)

        assert df is not None
        assert df[Parameter.TEMP].tolist() == [12.8, 12.5, 12.0]
        assert df[Parameter.PRES].iloc[0] == pytest.approx(1023.4)
        assert df[Parameter.WSPD].iloc[0] == pytest.approx(7.6)  # 2.1 m/s
        assert df[Parameter.CLDC].iloc[0] == 8
        # 0.5 mm, trace, none
        assert df[Parameter.PRCP].tolist() == [0.5, 0.0, 0.0]
