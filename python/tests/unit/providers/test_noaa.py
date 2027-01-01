"""
Units of the NOAA providers (GHCNd, GHCNh, ISD-Lite, METAR)

Fixtures: real NOAA files and METAR reports, trimmed to a few records (see
tests/fixtures/providers/README.md). The exceptions are the GHCNd ACMC line
(no station in GHCNd has a cloudiness value other than 0, so its values are
constructed), the GHCNh precipitation reports in TestGhcnhPrecipitationQuality
and the METAR of a high station in test_qnh_reduced_at_high_station.

The code is licensed under the MIT license.
"""

from datetime import datetime

import pandas as pd
import pytest

import meteostat as ms
from meteostat.enumerations import Parameter as P
from meteostat.providers.noaa import ghcnd, ghcnh, isd_lite, metar
from meteostat.typing import ProviderRequest

from .conftest import FIXTURES, FakeFTP, FakeResponse

NOAA = FIXTURES / "noaa"


class TestGhcnd:
    """GHCNd .dly files: tenths of °C, tenths of mm, mm (snow depth), tenths of m/s"""

    @pytest.fixture(autouse=True)
    def ftp(self, monkeypatch):
        monkeypatch.setattr(ghcnd, "connect_to_ftp", lambda: FakeFTP(NOAA / "ghcnd"))

    def get(self, station: str) -> pd.DataFrame:
        df = ghcnd.get_df(station)
        assert df is not None
        return df

    def test_temperatures_from_tenths(self):
        """Chicago O'Hare (USW00094846), January 1984"""
        df = self.get("USW00094846")
        assert df.loc[datetime(1984, 1, 1), P.TMAX] == -4.4  # -44
        assert df.loc[datetime(1984, 1, 1), P.TMIN] == -10.0  # -100
        assert df.loc[datetime(2005, 1, 2), P.TEMP] == 6.7  # TAVG 67

    def test_precipitation_from_tenths_of_mm(self):
        assert self.get("USW00094846").loc[datetime(1984, 1, 1), P.PRCP] == 4.8  # 48

    def test_snow_depth_from_mm(self):
        df = self.get("USW00094846")
        assert df.loc[datetime(1984, 1, 1), P.SNWD] == 12.7  # 127 mm
        assert df.loc[datetime(1984, 1, 2), P.SNWD] == 20.3  # 203 mm

    def test_wind_from_tenths_of_ms(self):
        df = self.get("USW00094846")
        assert df.loc[datetime(1984, 1, 3), P.WSPD] == pytest.approx(
            27.0
        )  # AWND 75 (7.5 m/s)
        assert df.loc[datetime(1984, 1, 3), P.WPGT] == pytest.approx(
            63.0
        )  # WSFG 175 (17.5 m/s)

    def test_sunshine_in_minutes(self):
        assert (
            self.get("USW00094846").loc[datetime(1984, 1, 4), P.TSUN] == 425
        )  # TSUN min

    def test_wind_direction_in_degrees(self):
        """SNOTEL site USS0009G09S"""
        assert self.get("USS0009G09S").loc[datetime(2012, 7, 1), P.WDIR] == 298  # AWDR

    def test_values_failing_quality_checks_are_dropped(self):
        """Hilo (USW00021504), March 2021: TMIN -410 with quality flag G"""
        df = self.get("USW00021504")
        assert df.loc[datetime(2021, 3, 30), P.TMIN] == 20.0  # 200, no flag
        assert pd.isna(df.loc[datetime(2021, 3, 31), P.TMIN])  # -410 GW
        assert df.loc[datetime(2021, 3, 31), P.TMAX] == 27.2  # 272, no flag

    def test_cloudiness_from_percent(self):
        """Constructed ACMC line: 0, 25, 50, 75, 100 %"""
        df = self.get("CONSTRUCTED")
        assert df[P.CLDC].dropna().tolist() == [0, 2, 4, 6, 8]


class TestGhcnh:
    """GHCNh PSV: °C, hPa, m/s, mm, mm (snow depth), km (visibility)"""

    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        monkeypatch.setattr(ghcnh, "ENDPOINT", f"{NOAA / 'ghcnh'}/")
        result = ghcnh.get_df("USW00094846", 2024)
        assert result is not None
        return result

    def test_temperature_and_humidity(self, df):
        row = df.loc[datetime(2024, 1, 9, 17)]  # report of 16:51
        assert row[P.TEMP] == 1.7
        assert row[P.RHUM] == 93

    def test_pressure_in_hpa(self, df):
        assert df.loc[datetime(2024, 1, 9, 17), P.PRES] == 987.1

    def test_wind_from_ms(self, df):
        row = df.loc[datetime(2024, 1, 9, 17)]
        assert row[P.WSPD] == 22.3  # 6.2 m/s
        assert row[P.WDIR] == 50
        assert df.loc[datetime(2024, 1, 9, 16), P.WSPD] == 24.1  # 6.7 m/s

    def test_gust_from_ms(self, df):
        assert df.loc[datetime(2024, 1, 9, 17), P.WPGT] == 35.3  # 9.8 m/s

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2024, 1, 9, 17), P.PRCP] == 1.5

    def test_snow_depth_from_mm(self, df):
        # 80 mm (GHCNd has 80 mm for the day as well)
        assert df.loc[datetime(2024, 1, 7, 12), P.SNWD] == 8.0

    def test_visibility_from_km(self, df):
        assert df.loc[datetime(2024, 1, 9, 17), P.VSBY] == 8047  # 8.047 km (5 mi)

    def test_values_failing_quality_checks_are_dropped(self, monkeypatch):
        """Scappoose (USW00004201), September 2006: -11.1 °C with quality code 6"""
        monkeypatch.setattr(ghcnh, "ENDPOINT", f"{NOAA / 'ghcnh'}/")
        df = ghcnh.get_df("USW00004201", 2006)
        assert df is not None
        assert df.loc[datetime(2006, 9, 1, 13), P.TEMP] == 8.9  # code 5 (passed)
        assert pd.isna(df.loc[datetime(2006, 9, 1, 14), P.TEMP])  # -11.1, code 6
        assert df.loc[datetime(2006, 9, 1, 14), P.WSPD] == 0  # code 5
        assert df.loc[datetime(2006, 9, 1, 15), P.DWPT] == 6.7  # code 5
        assert pd.isna(df.loc[datetime(2006, 9, 1, 15), P.RHUM])  # 69 %, code f
        assert pd.isna(df.loc[datetime(2006, 9, 2, 10), P.TEMP])  # -17.8, code 6

    def test_suspect_cooperative_precipitation_is_dropped(self, monkeypatch):
        """USC00410518, April 2005: 2.5 mm with quality code R (source 382)"""
        monkeypatch.setattr(ghcnh, "ENDPOINT", f"{NOAA / 'ghcnh'}/")
        df = ghcnh.get_df("USC00410518", 2005)
        assert df is not None
        assert df.loc[datetime(2005, 4, 22, 14), P.PRCP] == 0
        assert pd.isna(df.loc[datetime(2005, 4, 22, 15), P.PRCP])
        assert df.loc[datetime(2005, 4, 22, 16), P.PRCP] == 0


class TestGhcnhPrecipitationQuality:
    """Quality codes of precipitation reports (constructed)"""

    @pytest.fixture
    def get(self, monkeypatch, tmp_path):
        def _get(reports: list[tuple[str, float, str, str]]) -> pd.DataFrame:
            template = NOAA / "ghcnh/2024/psv/GHCNh_USW00094846_2024.psv"
            columns = pd.read_csv(template, sep="|", nrows=0).columns
            data = pd.DataFrame(
                reports,
                columns=pd.Index(
                    [
                        "DATE",
                        "precipitation",
                        "precipitation_Quality_Code",
                        "precipitation_Source_Code",
                    ]
                ),
            ).reindex(columns=columns)
            path = tmp_path / "2024" / "psv" / "GHCNh_CONSTRUCTED_2024.psv"
            path.parent.mkdir(parents=True)
            data.to_csv(path, sep="|", index=False)
            monkeypatch.setattr(ghcnh, "ENDPOINT", f"{tmp_path}/")
            df = ghcnh.get_df("CONSTRUCTED", 2024)
            assert df is not None
            return df

        return _get

    @pytest.mark.parametrize("code", ["A", "D", "R"])
    def test_cooperative_codes(self, get, code):
        df = get([("2024-01-09T13:00:00", 2.5, code, "382")])
        assert df[P.PRCP].isna().all()

    @pytest.mark.parametrize("code", ["A", "R"])
    def test_accepted_codes_of_other_sources(self, get, code):
        df = get([("2024-01-09T13:00:00", 2.5, code, "343")])
        assert df.loc[datetime(2024, 1, 9, 13), P.PRCP] == 2.5

    def test_no_partial_total_if_last_report_failed(self, get):
        df = get(
            [
                ("2024-01-09T13:00:00", 1.0, "5", "343"),
                ("2024-01-09T13:15:00", 16.5, "5", "343"),
                ("2024-01-09T13:35:00", 43.2, "5", "343"),
                ("2024-01-09T13:55:00", 47.2, "6", "343"),
                ("2024-01-09T14:00:00", None, None, None),
                ("2024-01-09T14:55:00", 3.0, "5", "343"),
            ]
        )
        assert df.loc[datetime(2024, 1, 9, 13), P.PRCP] == 1.0
        assert pd.isna(df.loc[datetime(2024, 1, 9, 14), P.PRCP])
        assert df.loc[datetime(2024, 1, 9, 15), P.PRCP] == 3.0

    def test_total_kept_if_earlier_report_failed(self, get):
        df = get(
            [
                ("2024-01-09T13:15:00", 99.0, "6", "343"),
                ("2024-01-09T13:55:00", 4.0, "5", "343"),
            ]
        )
        assert df.loc[datetime(2024, 1, 9, 14), P.PRCP] == 4.0

    def test_bufr_totals_are_dropped(self, get):
        """Hourly values of BUFR reports (source 412) cover unknown periods"""
        df = get(
            [
                ("2024-01-09T12:00:00", 253.5, None, "412"),
                ("2024-01-09T12:30:00", 1.5, None, "343"),
                ("2024-01-09T13:00:00", 253.0, None, "412"),
            ]
        )
        assert pd.isna(df.loc[datetime(2024, 1, 9, 12), P.PRCP])
        # Another source's value of the same hour is kept
        assert df.loc[datetime(2024, 1, 9, 13), P.PRCP] == 1.5


class TestIsdLite:
    """ISD-Lite: tenths of °C, hPa, m/s and mm; okta codes; trace precipitation -1"""

    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        monkeypatch.setattr(isd_lite, "ISD_LITE_ENDPOINT", f"{NOAA / 'isd_lite'}/")
        result = isd_lite.get_df("725300", "94846", 2024)
        assert result is not None
        return result

    def test_temperature_from_tenths(self, df):
        assert df.loc[datetime(2024, 1, 9, 16), P.TEMP] == 1.7  # 17

    def test_pressure_from_tenths(self, df):
        assert df.loc[datetime(2024, 1, 9, 16), P.PRES] == 990.8  # 9908

    def test_wind_from_tenths_of_ms(self, df):
        row = df.loc[datetime(2024, 1, 9, 16)]
        assert row[P.WSPD] == 24.1  # 67 (6.7 m/s)
        assert row[P.WDIR] == 70

    def test_precipitation_from_tenths_of_mm(self, df):
        assert df.loc[datetime(2024, 1, 9, 16), P.PRCP] == 1.5  # 15
        assert df.loc[datetime(2024, 1, 9, 15), P.PRCP] == 0.0  # -1: trace
        assert df.loc[datetime(2024, 1, 1, 1), P.PRCP] == 0.0  # -1: trace

    def test_cloud_cover_in_oktas(self, df):
        assert df.loc[datetime(2024, 1, 9, 15), P.CLDC] == 8


class TestMetar:
    """
    Real METAR reports: knots and m/s, hPa and inHg, m and statute miles,
    precipitation and snow depth in inches (US)
    """

    @pytest.fixture(autouse=True)
    def user_agent(self, monkeypatch):
        monkeypatch.setattr(ms.config, "aviationweather_user_agent", "meteostat-tests")

    def get(
        self,
        monkeypatch,
        station: str,
        elevation: int | None = None,
        text: bytes | None = None,
    ) -> pd.DataFrame:
        if text is None:
            text = (NOAA / "metar" / f"{station}.txt").read_bytes()
        monkeypatch.setattr(
            metar.network_service, "get", lambda url, **kwargs: FakeResponse(text)
        )
        df = metar.get_df(station, elevation)
        assert df is not None
        return df

    @staticmethod
    def at(df: pd.DataFrame, day: int, hour: int) -> pd.Series:
        """python-metar dates reports in the current month: select by day and hour"""
        times = [time for time in df.index if time.day == day and time.hour == hour]
        assert len(times) == 1
        return df.loc[times[0]]

    def test_us_units(self, monkeypatch):
        # KJFK 070951Z 19021G28KT 6SM ... A2956 ... SLP008 P0019 T01560150
        row = self.at(self.get(monkeypatch, "KJFK"), 7, 10)
        assert row[P.TEMP] == 15.6
        assert row[P.WSPD] == 38.9  # 21 kt, rounded
        assert row[P.WPGT] == 51.9  # 28 kt
        assert row[P.VSBY] == 9656.1  # 6 statute miles
        assert row[P.PRCP] == 4.8  # 0.19 in

    def test_sea_level_pressure_from_slp_remark(self, monkeypatch):
        # KJFK 070951Z ... A2956 (1001.0 hPa) ... SLP008: 1000.8 hPa
        row = self.at(self.get(monkeypatch, "KJFK"), 7, 10)
        assert row[P.PRES] == 1000.8

    def test_slp_remark_is_not_reduced(self, monkeypatch):
        # KJFK (4 m) 070951Z ... SLP008: already at sea level
        row = self.at(self.get(monkeypatch, "KJFK", 4), 7, 10)
        assert row[P.PRES] == 1000.8

    def test_qnh_reduced_with_observed_temperature(self, monkeypatch):
        # EDDF (111 m) 070950Z ... M01/M04 Q1041: QNH -> station pressure,
        # reduced with -1 °C instead of the standard atmosphere's 14.3 °C
        row = self.at(self.get(monkeypatch, "EDDF", 111), 7, 10)
        assert row[P.PRES] == 1041.8

    def test_qnh_reduced_at_high_station(self, monkeypatch):
        # Constructed: La Paz (SLLP, 4061 m) at 8 °C, 19.4 K warmer than the
        # standard atmosphere: the sea-level pressure is far below the QNH
        text = b"METAR SLLP 071000Z 27005KT 9999 FEW030 08/M04 Q1028"
        row = self.at(self.get(monkeypatch, "SLLP", 4061, text), 7, 10)
        assert row[P.PRES] == 994.4

    def test_qnh_without_elevation(self, monkeypatch):
        # EDDF 070950Z ... Q1041: without elevation, the QNH is the closest value
        row = self.at(self.get(monkeypatch, "EDDF"), 7, 10)
        assert row[P.PRES] == 1041

    def test_fetch_passes_elevation(self, monkeypatch):
        text = (NOAA / "metar" / "EDDF.txt").read_bytes()
        monkeypatch.setattr(
            metar.network_service, "get", lambda url, **kwargs: FakeResponse(text)
        )
        station = ms.Station(id="10637", elevation=111, identifiers={"icao": "EDDF"})
        df = metar.fetch(
            ProviderRequest(
                station=station,
                parameters=[P.PRES],
                start=datetime(2000, 1, 1),
                end=datetime(2100, 1, 1),
            )
        )
        assert df is not None
        assert self.at(df, 7, 10)[P.PRES] == 1041.8

    def test_snow_depth_from_inches(self, monkeypatch):
        # PANC 070553Z ... A2919 RMK AO2 SLP886 4/007
        row = self.at(self.get(monkeypatch, "PANC"), 7, 6)
        assert row[P.SNWD] == 17.8  # 7 in
        assert row[P.PRES] == 988.6  # SLP886
        assert row[P.VSBY] == 16093.4  # 10 statute miles

    def test_knots_and_hectopascals(self, monkeypatch):
        # EDDF 070950Z AUTO VRB02KT 9999 OVC007 M01/M04 Q1041
        row = self.at(self.get(monkeypatch, "EDDF"), 7, 10)
        assert row[P.WSPD] == pytest.approx(3.7, abs=0.05)  # 2 kt
        assert row[P.VSBY] == 10000

    def test_meters_per_second(self, monkeypatch):
        # UUEE 071000Z 28005MPS 9000 ... Q1018
        row = self.at(self.get(monkeypatch, "UUEE"), 7, 10)
        assert row[P.WSPD] == pytest.approx(18.0)  # 5 m/s
        assert row[P.WDIR] == 280
        assert row[P.VSBY] == 9000
        assert row[P.PRES] == 1018
