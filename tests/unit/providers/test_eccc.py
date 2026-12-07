"""
Units of the ECCC providers (hourly, daily, monthly)

Fixtures: real responses of the MSC GeoMet API (api.weather.gc.ca), trimmed
to a few records (see tests/fixtures/providers/README.md).

ECCC units: °C, %, mm, cm (snow), km/h, wind direction in tens of degrees,
visibility in km.

The code is licensed under the MIT license.
"""

from datetime import datetime

import pandas as pd
import pytest

from meteostat.enumerations import Parameter as P
from meteostat.providers.eccc import daily, hourly, monthly

from .conftest import FIXTURES, fixture_response

ECCC = FIXTURES / "eccc"


def serve(monkeypatch, module, name: str) -> None:
    monkeypatch.setattr(
        module.network_service,
        "get",
        lambda url, **kwargs: fixture_response(ECCC / name),
    )


class TestEcccHourly:
    def get(self, monkeypatch, climate_id: str) -> pd.DataFrame:
        serve(monkeypatch, hourly, f"hourly_{climate_id}.json")
        df = hourly.get_df(climate_id, 2025, "EST")
        assert df is not None
        return df

    def test_temperature_and_humidity(self, monkeypatch):
        """Ottawa CDA RCS (6105978)"""
        row = self.get(monkeypatch, "6105978").loc[datetime(2025, 4, 3, 7)]
        assert row[P.TEMP] == 0.2
        assert row[P.RHUM] == 96

    def test_precipitation_in_mm(self, monkeypatch):
        df = self.get(monkeypatch, "6105978")
        assert df.loc[datetime(2025, 4, 3, 6), P.PRCP] == 3.4
        assert df.loc[datetime(2025, 4, 3, 7), P.PRCP] == 5

    def test_wind(self, monkeypatch):
        row = self.get(monkeypatch, "6105978").loc[datetime(2025, 4, 3, 7)]
        assert row[P.WSPD] == 12  # km/h
        assert row[P.WDIR] == 110  # 11 tens of degrees

    def test_visibility_from_km(self, monkeypatch):
        """Ottawa Intl (6106001)"""
        df = self.get(monkeypatch, "6106001")
        assert df.loc[datetime(2025, 4, 3, 6), P.VSBY] == pytest.approx(3200)  # 3.2 km
        assert df.loc[datetime(2025, 4, 3, 4), P.VSBY] == pytest.approx(
            12900
        )  # 12.9 km


class TestEcccDaily:
    """Toronto Intl A (6158731), 2025-02-05..10"""

    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        serve(monkeypatch, daily, "daily_6158731.json")
        result = daily.get_df("6158731", 2025)
        assert result is not None
        return result

    def test_temperatures(self, df):
        row = df.loc[datetime(2025, 2, 6)]
        assert row[P.TEMP] == -2.1
        assert row[P.TMAX] == 0.6
        assert row[P.TMIN] == -4.8

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2025, 2, 8), P.PRCP] == 9.2

    def test_snow_in_cm(self, df):
        assert df.loc[datetime(2025, 2, 9), P.SNWD] == 16  # snow on ground, cm
        assert df.loc[datetime(2025, 2, 8), P.SNOW] == 12.6  # snowfall, cm

    def test_gust_in_kmh(self, df):
        assert df.loc[datetime(2025, 2, 6), P.WPGT] == 85


class TestEcccMonthly:
    """Delhi CS (6131983), 2005"""

    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        serve(monkeypatch, monthly, "monthly_6131983.json")
        result = monthly.get_df("6131983")
        assert result is not None
        return result

    def test_temperatures(self, df):
        row = df.loc[datetime(2005, 7, 1)]
        assert row[P.TEMP] == pytest.approx(22.14, abs=0.01)
        # MAX/MIN_TEMPERATURE are the month's extremes (the highest daily
        # maximum of July 2005 was 34.4 °C, the lowest daily minimum 8.9 °C)
        assert row[P.TXMX] == 34.4
        assert row[P.TXMN] == 8.9

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2005, 7, 1), P.PRCP] == 158
        assert df.loc[datetime(2005, 7, 1), P.PDAY] == 8
