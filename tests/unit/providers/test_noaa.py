"""
Units of the NOAA providers (GHCNd, GHCNh, ISD-Lite, METAR)

Fixtures: real NOAA files and METAR reports, trimmed to a few records (see
tests/fixtures/providers/README.md). The only exception is the GHCNd ACMC
line: no station in GHCNd has a cloudiness value other than 0, so its values
are constructed.

The code is licensed under the MIT license.
"""

from datetime import datetime

import pandas as pd
import pytest

import meteostat as ms
from meteostat.enumerations import Parameter as P
from meteostat.providers.noaa import ghcnd, ghcnh, isd_lite, metar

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

    def get(self, monkeypatch, station: str) -> pd.DataFrame:
        text = (NOAA / "metar" / f"{station}.txt").read_bytes()
        monkeypatch.setattr(
            metar.network_service, "get", lambda url, **kwargs: FakeResponse(text)
        )
        df = metar.get_df(station)
        assert df is not None
        return df

    @staticmethod
    def at(df: pd.DataFrame, day: int, hour: int) -> pd.Series:
        """python-metar dates reports in the current month: select by day and hour"""
        times = [time for time in df.index if time.day == day and time.hour == hour]
        assert len(times) == 1
        return df.loc[times[0]]

    def test_us_units(self, monkeypatch):
        # KJFK 070951Z 19021G28KT 6SM ... A2956 ... P0019 T01560150
        row = self.at(self.get(monkeypatch, "KJFK"), 7, 10)
        assert row[P.TEMP] == 15.6
        assert row[P.WSPD] == pytest.approx(38.9, abs=0.05)  # 21 kt
        assert row[P.WPGT] == pytest.approx(51.9, abs=0.05)  # 28 kt
        assert row[P.PRES] == pytest.approx(1001.0, abs=0.05)  # 29.56 inHg
        assert row[P.VSBY] == pytest.approx(9656, abs=1)  # 6 statute miles
        assert row[P.PRCP] == pytest.approx(4.83, abs=0.01)  # 0.19 in

    def test_snow_depth_from_inches(self, monkeypatch):
        # PANC 070553Z ... 4/007
        row = self.at(self.get(monkeypatch, "PANC"), 7, 6)
        assert row[P.SNWD] == pytest.approx(17.78, abs=0.01)  # 7 in
        assert row[P.PRES] == pytest.approx(988.5, abs=0.05)  # 29.19 inHg
        assert row[P.VSBY] == pytest.approx(16093, abs=1)  # 10 statute miles

    def test_knots_and_hectopascals(self, monkeypatch):
        # EDDF 070950Z AUTO VRB02KT 9999 OVC007 M01/M04 Q1041
        row = self.at(self.get(monkeypatch, "EDDF"), 7, 10)
        assert row[P.WSPD] == pytest.approx(3.7, abs=0.05)  # 2 kt
        assert row[P.PRES] == 1041
        assert row[P.VSBY] == 10000

    def test_meters_per_second(self, monkeypatch):
        # UUEE 071000Z 28005MPS 9000 ... Q1018
        row = self.at(self.get(monkeypatch, "UUEE"), 7, 10)
        assert row[P.WSPD] == pytest.approx(18.0)  # 5 m/s
        assert row[P.WDIR] == 280
        assert row[P.VSBY] == 9000
        assert row[P.PRES] == 1018
