"""
Units of the DWD providers (hourly, daily, monthly, CLIMAT, POI)

Fixtures: real DWD Open Data files, trimmed to a few rows (see
tests/fixtures/providers/README.md). Raw values in the comments are the
values in the fixture, in the source's units.

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta, timezone
from ftplib import FTP
from pathlib import Path
from zipfile import ZipFile

import pandas as pd
import pytest

import meteostat as ms
from meteostat.enumerations import Parameter as P
from meteostat.providers.dwd import climat, daily, hourly, monthly, mosmix, poi
from meteostat.typing import ProviderRequest

from .conftest import FIXTURES, FakeFTP, fixture_response

DWD_FTP = FIXTURES / "dwd" / "ftp"


@pytest.fixture
def dwd_ftp(monkeypatch):
    for module in (hourly, daily, monthly, climat):
        monkeypatch.setattr(module, "get_ftp_connection", lambda: FakeFTP(DWD_FTP))
    # The fixtures only have the "recent" files
    monkeypatch.setattr(ms.config, "dwd_hourly_modes", ["recent"])
    monkeypatch.setattr(ms.config, "dwd_daily_modes", ["recent"])
    monkeypatch.setattr(ms.config, "dwd_climat_modes", ["recent"])


def request(station: ms.Station, parameters, start, end) -> ProviderRequest:
    return ProviderRequest(station=station, parameters=parameters, start=start, end=end)


class TestDwdHourly:
    """Frankfurt/Main (01420): stundenwerte_*_01420_akt.zip"""

    @pytest.fixture
    def df(self, dwd_ftp) -> pd.DataFrame:
        station = ms.Station(id="10637", identifiers={"national": "01420"})
        parameters = [
            P.TEMP,
            P.RHUM,
            P.PRCP,
            P.WSPD,
            P.WDIR,
            P.PRES,
            P.TSUN,
            P.CLDC,
            P.VSBY,
            P.COCO,
        ]
        result = hourly.fetch(
            request(station, parameters, datetime(2026, 1, 1), datetime(2026, 11, 30))
        )
        assert result is not None
        return result

    def test_temperature_and_humidity(self, df):
        row = df.loc[datetime(2026, 11, 20, 9)]
        assert row[P.TEMP] == 10.2  # TT_TU °C
        assert row[P.RHUM] == 78  # RF_TU %

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2026, 11, 20, 12), P.PRCP] == 2.7  # R1 mm

    def test_wind_speed_from_ms(self, df):
        assert df.loc[datetime(2026, 11, 20, 9), P.WSPD] == 27.7  # F 7.7 m/s
        assert df.loc[datetime(2026, 11, 20, 12), P.WSPD] == 18.7  # F 5.2 m/s
        assert df.loc[datetime(2026, 11, 20, 14), P.WDIR] == 240  # D °

    def test_pressure_at_sea_level(self, df):
        # P (MSL) 1002.1 hPa, not P0 (station level) 989.6 hPa
        assert df.loc[datetime(2026, 11, 20, 9), P.PRES] == 1002.1

    def test_sunshine_in_minutes(self, df):
        assert df.loc[datetime(2026, 11, 24, 10), P.TSUN] == 28  # SD_SO min
        assert df.loc[datetime(2026, 11, 24, 12), P.TSUN] == 60

    def test_cloud_cover_in_oktas(self, df):
        assert df.loc[datetime(2026, 1, 26, 1), P.CLDC] == 7  # V_N okta
        assert df.loc[datetime(2026, 1, 26, 2), P.CLDC] == 8
        # -1: sky not visible
        assert pd.isna(df.loc[datetime(2026, 1, 26, 0), P.CLDC])

    def test_visibility_in_meters(self, df):
        assert df.loc[datetime(2026, 11, 20, 9), P.VSBY] == 64910  # V_VV m
        assert df.loc[datetime(2026, 11, 20, 12), P.VSBY] == 13550

    def test_weather_condition(self, df):
        assert df.loc[datetime(2026, 11, 20, 11), P.COCO] == 7  # WW 161: light rain
        assert pd.isna(df.loc[datetime(2026, 11, 20, 10), P.COCO])  # WW -1


class TestDwdHourlyFileMatch:
    """Matching a station's file, by national ID, among historical files"""

    @pytest.fixture(autouse=True)
    def historical_files(self, monkeypatch, tmp_path: Path):
        """File names of DWD, with one constructed row each"""
        directory = tmp_path / hourly.BASE_DIR.strip("/") / "air_temperature/historical"
        directory.mkdir(parents=True)
        for station, period, temp in (
            ("00044", "20070401_20251231", 4.4),
            ("00704", "19910101_20251231", 7.4),
        ):
            name = f"stundenwerte_TU_{station}_{period}_hist.zip"
            with ZipFile(directory / name, "w") as zipped:
                zipped.writestr(
                    f"produkt_tu_stunde_{period}_{station}.txt",
                    "STATIONS_ID;MESS_DATUM;QN_9;TT_TU;RF_TU;eor\n"
                    f"{station};2024010100;3;{temp};90.0;eor\n",
                )
        monkeypatch.setattr(hourly, "get_ftp_connection", lambda: FakeFTP(tmp_path))

    def test_ignores_start_date_matching_station_id(self):
        # The record of 00044 starts on 2007-04-01, which contains 00704
        df = hourly.get_df("air_temperature", "historical", "00704")
        assert df is not None
        assert df[P.TEMP].to_list() == [7.4]

    def test_returns_none_without_file_of_station(self):
        # 07040 is part of that date as well, but has no file
        assert hourly.get_df("air_temperature", "historical", "07040") is None


class TestDwdDaily:
    """Dresden-Klotzsche (01048, 227 m): tageswerte_KL_01048_akt.zip"""

    @pytest.fixture
    def df(self, dwd_ftp) -> pd.DataFrame:
        station = ms.Station(
            id="10488", elevation=227, identifiers={"national": "01048"}
        )
        result = daily.fetch(
            request(station, [P.TEMP], datetime(2026, 1, 1), datetime(2026, 1, 31))
        )
        assert result is not None
        return result

    def test_temperatures(self, df):
        row = df.loc[datetime(2026, 1, 4)]
        assert row[P.TEMP] == -0.7  # TMK °C
        assert row[P.TMAX] == 0.7  # TXK
        assert row[P.TMIN] == -3.0  # TNK
        assert row[P.RHUM] == 73  # UPM %

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2026, 1, 4), P.PRCP] == 0.3  # RSK mm

    def test_snow_depth_in_cm(self, df):
        assert df.loc[datetime(2026, 1, 4), P.SNWD] == 1  # SHK_TAG cm
        assert df.loc[datetime(2026, 1, 10), P.SNWD] == 6

    def test_wind_from_ms(self, df):
        row = df.loc[datetime(2026, 1, 4)]
        assert row[P.WSPD] == 24.8  # FM 6.9 m/s
        assert row[P.WPGT] == 64.1  # FX 17.8 m/s

    def test_sunshine_from_hours(self, df):
        assert df.loc[datetime(2026, 1, 4), P.TSUN] == 54  # SDK 0.9 h
        assert df.loc[datetime(2026, 1, 10), P.TSUN] == 150  # SDK 2.5 h

    def test_pressure_reduced_to_sea_level(self, df):
        # PM is at station level: 979.1 hPa at 227 m and -0.7 °C is ~1007.3 hPa MSL
        assert df.loc[datetime(2026, 1, 4), P.PRES] == pytest.approx(1007.3, abs=0.2)
        assert df.loc[datetime(2026, 1, 10), P.PRES] == pytest.approx(1009.2, abs=0.2)

    def test_cloud_cover_in_oktas(self, df):
        assert df.loc[datetime(2026, 1, 4), P.CLDC] == 6.6  # NM okta (daily mean)


class TestDwdMonthly:
    """Frankfurt/Main (01420): monatswerte_KL_01420_akt.zip"""

    @pytest.fixture
    def df(self, dwd_ftp) -> pd.DataFrame:
        station = ms.Station(id="10637", identifiers={"national": "01420"})
        result = monthly.fetch(
            request(station, [P.TEMP], datetime(2026, 6, 1), datetime(2026, 8, 31))
        )
        assert result is not None
        return result

    def test_temperatures(self, df):
        row = df.loc[datetime(2026, 6, 1)]
        assert row[P.TEMP] == 22.2  # MO_TT 22.19 °C
        assert row[P.TMAX] == 28.8  # MO_TX 28.76
        assert row[P.TMIN] == 15.3  # MO_TN 15.33
        assert row[P.TXMX] == 41.1  # MX_TX
        assert row[P.TXMN] == 7.0  # MX_TN

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2026, 6, 1), P.PRCP] == 62.8  # MO_RR mm

    def test_sunshine_from_hours(self, df):
        assert df.loc[datetime(2026, 6, 1), P.TSUN] == 16066  # MO_SD_S 267.77 h

    def test_gust_from_ms(self, df):
        assert df.loc[datetime(2026, 6, 1), P.WPGT] == 63.0  # MX_FX 17.5 m/s


class TestDwdClimat:
    """Frankfurt/Main (10637): CLIMAT monthly/qc/*/recent/10637.txt, year 2025"""

    @pytest.fixture
    def df(self, dwd_ftp) -> pd.DataFrame:
        station = ms.Station(id="10637", identifiers={"wmo": "10637"})
        parameters = [P.PRCP, P.TEMP, P.TMAX, P.TMIN, P.TXMX, P.TXMN, P.PRES, P.TSUN]
        result = climat.fetch(
            request(station, parameters, datetime(2025, 1, 1), datetime(2025, 12, 31))
        )
        assert result is not None
        return result

    def test_temperatures(self, df):
        row = df.loc[datetime(2025, 1, 1)]
        assert row[P.TEMP] == 3.2
        assert row[P.TMAX] == 6.6
        assert row[P.TMIN] == 0.2
        assert row[P.TXMX] == 16.2
        assert row[P.TXMN] == -5.9

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2025, 7, 1), P.PRCP] == 124.0

    def test_pressure_in_hpa(self, df):
        assert df.loc[datetime(2025, 2, 1), P.PRES] == 1025.2

    def test_sunshine_from_hours(self, df):
        assert df.loc[datetime(2025, 1, 1), P.TSUN] == 3600  # 60 h
        assert df.loc[datetime(2025, 6, 1), P.TSUN] == 17220  # 287 h
        assert pd.isna(df.loc[datetime(2025, 3, 1), P.TSUN])  # missing


class TestDwdClimatFindFile:
    """Matching a station's file, by WMO ID, in an FTP listing"""

    class Listing(FTP):
        """FTP without a connection, listing the given files"""

        def __init__(self, files: list[str]):
            super().__init__()
            self.files = files

        def cwd(self, dirname: str) -> str:
            return ""

        def nlst(self, *args: str) -> list[str]:
            return self.files

    def find(self, files: list[str], mode: str, station_code: str):
        return climat.find_file(
            self.Listing(files), mode, "air_temperature_mean", station_code
        )

    def test_ignores_start_date_matching_wmo_id(self):
        # Vostok's record starts in 1957-04, which reads like Griffith's 95704
        files = ["89606_195704_202312.txt", "94203_195202_202312.txt"]
        assert self.find(files, "historical", "95704") is None
        assert self.find(files, "historical", "95202") is None

    def test_picks_latest_historical_file_of_station(self):
        files = [
            "10637_194901_202212.txt",
            "10637_194901_202312.txt",
            "76342_106370_202312.txt",
        ]
        assert self.find(files, "historical", "10637") == "10637_194901_202312.txt"

    def test_recent_file_matches_whole_name(self):
        files = ["10637.txt", "110637.txt", "106370.txt"]
        assert self.find(files, "recent", "10637") == "10637.txt"
        assert self.find(files, "recent", "06370") is None


class TestDwdPoi:
    """
    POI files of Dresden-Klotzsche (10488) and Fichtelberg (10578), 2026-12-06/07,
    and Berlin-Dahlem (10381), 2026-12-25/26
    """

    @pytest.fixture(autouse=True)
    def local_poi(self, monkeypatch):
        monkeypatch.setattr(
            poi, "ENDPOINT", str(FIXTURES / "dwd" / "poi" / "{station}-BEOB.csv")
        )

    def get(self, station: str) -> pd.DataFrame:
        df = poi.get_df(station)
        assert df is not None
        return df

    def test_temperature_humidity_pressure(self):
        row = self.get("10488").loc[datetime(2026, 12, 7, 8)]
        assert row[P.TEMP] == -1.6  # Grad C
        assert row[P.RHUM] == 96  # %
        assert row[P.PRES] == 1041.5  # hPa (MSL)

    def test_snow_depth_in_cm(self):
        assert self.get("10488").loc[datetime(2026, 12, 7, 8), P.SNWD] == 1  # cm
        assert self.get("10578").loc[datetime(2026, 12, 7, 9), P.SNWD] == 5

    def test_visibility_from_km(self):
        assert self.get("10488").loc[datetime(2026, 12, 7, 8), P.VSBY] == 1200  # 1.2 km
        assert self.get("10578").loc[datetime(2026, 12, 7, 6), P.VSBY] == 75000  # 75 km

    def test_wind_in_kmh(self):
        row = self.get("10488").loc[datetime(2026, 12, 7, 8)]
        assert row[P.WSPD] == 8  # km/h
        assert row[P.WPGT] == 13  # km/h
        assert row[P.WDIR] == 300  # Grad

    def test_precipitation_in_mm(self):
        assert self.get("10488").loc[datetime(2026, 12, 6, 22), P.PRCP] == 0.2  # mm

    def test_sunshine_in_minutes(self):
        assert self.get("10488").loc[datetime(2026, 12, 6, 13), P.TSUN] == 3  # min
        assert self.get("10578").loc[datetime(2026, 12, 7, 9), P.TSUN] == 24

    def test_cloud_cover_from_percent(self):
        df = self.get("10578")
        assert df.loc[datetime(2026, 12, 7, 9), P.CLDC] == 8  # 100 %
        assert df.loc[datetime(2026, 12, 7, 6), P.CLDC] == 6  # 75 %
        assert df.loc[datetime(2026, 12, 7, 5), P.CLDC] == 0  # 0 %

    def test_weather_condition(self):
        df = self.get("10488")
        assert df.loc[datetime(2026, 12, 7, 8), P.COCO] == 4  # 4: overcast
        assert df.loc[datetime(2026, 12, 6, 22), P.COCO] == 15  # 15: snowfall

    def test_weather_condition_with_missing_values(self):
        df = self.get("10381")
        assert pd.isna(df.loc[datetime(2026, 12, 26, 6), P.COCO])  # ---
        assert df.loc[datetime(2026, 12, 26, 7), P.COCO] == 7  # 7: light rain
        assert df.loc[datetime(2026, 12, 26, 8), P.COCO] == 5  # 5: fog
        assert df.loc[datetime(2026, 12, 25, 8), P.COCO] == 3  # 3: cloudy

    @pytest.mark.parametrize("code", ["x", float("inf"), 8.5, None])
    def test_unexpected_weather_code(self, code):
        assert poi.get_coco(code) is None

    def test_missing_values(self):
        assert pd.isna(self.get("10578").loc[datetime(2026, 12, 7, 9), P.PRES])  # ---


class TestDwdMosmix:
    """MOSMIX_L forecast of Frankfurt/Main (10637), issued 2026-12-07 09:00 UTC"""

    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        kmz = FIXTURES / "dwd" / "mosmix" / "MOSMIX_L_LATEST_10637.kmz"
        monkeypatch.setattr(
            mosmix.network_service, "get", lambda url, **kwargs: fixture_response(kmz)
        )
        # The fixture is an old forecast
        monkeypatch.setattr(ms.config, "dwd_mosmix_staleness_threshold", 10**10)
        result = mosmix.get_df("10637")
        assert result is not None
        return result

    def test_temperature_from_kelvin(self, df):
        row = df.loc[datetime(2026, 12, 7, 10)]
        assert row[P.TEMP] == -1.6  # TTT 271.55 K
        assert row[P.RHUM] == pytest.approx(88, abs=1)  # from Td 269.85 K

    def test_pressure_from_pa(self, df):
        assert df.loc[datetime(2026, 12, 7, 10), P.PRES] == 1042.5  # PPPP 104250 Pa

    def test_wind_from_ms(self, df):
        row = df.loc[datetime(2026, 12, 7, 10)]
        assert row[P.WSPD] == 5.5  # FF 1.54 m/s
        assert row[P.WPGT] == 11.1  # FX1 3.09 m/s
        assert row[P.WDIR] == 94  # DD °

    def test_sunshine_from_seconds(self, df):
        assert df.loc[datetime(2026, 12, 7, 10), P.TSUN] == 4  # SunD1 240 s
        assert df.loc[datetime(2026, 12, 7, 13), P.TSUN] == 10  # SunD1 600 s

    def test_cloud_cover_from_percent(self, df):
        assert df.loc[datetime(2026, 12, 7, 10), P.CLDC] == 8  # N 99 %
        assert df.loc[datetime(2026, 12, 7, 15), P.CLDC] == 7  # N 86 %

    def test_visibility_in_meters(self, df):
        assert df.loc[datetime(2026, 12, 7, 10), P.VSBY] == 12500  # VV m

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2026, 12, 8, 8), P.PRCP] == 0.2  # RR1c kg/m²

    def test_weather_condition(self, df):
        assert df.loc[datetime(2026, 12, 7, 10), P.COCO] == 4  # ww 3: overcast
        assert df.loc[datetime(2026, 12, 8, 8), P.COCO] == 7  # ww 61: light rain


def fake_datetime(hours_after_issue: float, utc_offset: float) -> type[datetime]:
    """datetime whose now() is the given time after the fixture's issue time"""
    utc_now = datetime(2026, 12, 7, 9, tzinfo=timezone.utc) + timedelta(
        hours=hours_after_issue
    )

    class FakeDatetime(datetime):
        @classmethod
        def now(cls, tz=None):
            if tz is None:
                # Naive local time of a machine at the given UTC offset
                local = utc_now + timedelta(hours=utc_offset)
                return local.replace(tzinfo=None)
            return utc_now.astimezone(tz)

    return FakeDatetime


@pytest.mark.parametrize(
    "hours_after_issue, utc_offset, fresh",
    [
        (2, 0, True),
        (2, 13, True),  # New Zealand summer time
        (6, 9, True),  # Japan
        (13, 0, False),
        (13, -10, False),  # Hawaii
    ],
)
def test_dwd_mosmix_staleness_in_utc(monkeypatch, hours_after_issue, utc_offset, fresh):
    kmz = FIXTURES / "dwd" / "mosmix" / "MOSMIX_L_LATEST_10637.kmz"
    monkeypatch.setattr(
        mosmix.network_service, "get", lambda url, **kwargs: fixture_response(kmz)
    )
    monkeypatch.setattr(
        mosmix, "datetime", fake_datetime(hours_after_issue, utc_offset)
    )

    result = mosmix.get_df("10637")

    assert (result is not None) is fresh
