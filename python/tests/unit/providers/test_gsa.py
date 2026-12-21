"""
Units of the GeoSphere Austria providers (hourly, daily, monthly, SYNOP)

Fixtures: real responses of the GeoSphere Austria Data Hub API, Wien Hohe
Warte (5904, 198 m; SYNOP: 11035), trimmed to a few time steps (see
tests/fixtures/providers/README.md).

GSA units (from the API's metadata): °C, %, mm, cm (snow depth), m/s,
°, hPa (hourly "pred" at sea level, the others at station level), hours
(sunshine), 1/100 (cloud cover), SYNOP cloud cover as a code, W/m² (hourly
global radiation) and J/cm² (daily and monthly sums of global radiation).

The code is licensed under the MIT license.
"""

from datetime import datetime

import pandas as pd
import pytest

import meteostat as ms
from meteostat.enumerations import Parameter as P
from meteostat.providers.gsa import daily, hourly, monthly, synop
from meteostat.typing import ProviderRequest

from .conftest import FIXTURES, fixture_response

GSA = FIXTURES / "gsa"


def fetch(
    monkeypatch, module, fixture: str, station: ms.Station, parameters, start, end
) -> pd.DataFrame:
    monkeypatch.setattr(
        module.network_service,
        "get",
        lambda url, **kwargs: fixture_response(GSA / fixture),
    )
    df = module.fetch(
        ProviderRequest(station=station, parameters=parameters, start=start, end=end)
    )
    assert df is not None
    return df


WIEN = ms.Station(
    id="11035", elevation=198, identifiers={"national": "5904", "wmo": "11035"}
)


class TestGsaHourly:
    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        parameters = [
            P.TEMP,
            P.PRCP,
            P.PRES,
            P.WSPD,
            P.WPGT,
            P.WDIR,
            P.RHUM,
            P.TSUN,
            P.SNWD,
            P.SGHI,
        ]
        return fetch(
            monkeypatch,
            hourly,
            "klima-v2-1h_5904.json",
            WIEN,
            parameters,
            datetime(2026, 1, 9),
            datetime(2026, 1, 11, 23),
        )

    def test_temperature_humidity_pressure(self, df):
        row = df.loc[datetime(2026, 1, 9, 9)]
        assert row[P.TEMP] == -4.8  # tl °C
        assert row[P.RHUM] == 89  # rf %
        assert row[P.PRES] == 1004.4  # pred: already reduced to sea level

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2026, 1, 9, 10), P.PRCP] == 1.2  # rr mm

    def test_snow_depth_in_cm(self, df):
        assert df.loc[datetime(2026, 1, 9, 10), P.SNWD] == 2  # sh cm
        assert df.loc[datetime(2026, 1, 11, 10), P.SNWD] == 4

    def test_wind_from_ms(self, df):
        row = df.loc[datetime(2026, 1, 11, 10)]
        assert row[P.WSPD] == 27.4  # ff 7.6 m/s
        assert row[P.WPGT] == 64.1  # ffx 17.8 m/s
        assert row[P.WDIR] == 292  # dd °

    def test_sunshine_from_hours(self, df):
        assert df.loc[datetime(2026, 1, 11, 10), P.TSUN] == 48  # so_h 0.8 h

    def test_global_radiation_in_wm2(self, df):
        assert df.loc[datetime(2026, 1, 11, 10), P.SGHI] == 258  # cglo W/m²


class TestGsaDaily:
    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        parameters = [
            P.TEMP,
            P.TMAX,
            P.TMIN,
            P.PRCP,
            P.SNWD,
            P.WSPD,
            P.WPGT,
            P.PRES,
            P.RHUM,
            P.TSUN,
            P.CLDC,
            P.SGHI,
        ]
        return fetch(
            monkeypatch,
            daily,
            "klima-v2-1d_5904.json",
            WIEN,
            parameters,
            datetime(2026, 1, 9),
            datetime(2026, 1, 11),
        )

    def test_temperatures(self, df):
        row = df.loc[datetime(2026, 1, 11)]
        assert row[P.TEMP] == -4.2  # tl_mittel
        assert row[P.TMAX] == -1.2  # tlmax
        assert row[P.TMIN] == -7.2  # tlmin
        assert row[P.RHUM] == 59  # rf_mittel

    def test_precipitation_and_snow(self, df):
        assert df.loc[datetime(2026, 1, 9), P.PRCP] == 3.9  # rr mm
        assert df.loc[datetime(2026, 1, 10), P.SNWD] == 3  # sh cm

    def test_wind_from_ms(self, df):
        row = df.loc[datetime(2026, 1, 11)]
        assert row[P.WSPD] == 24.1  # vv_mittel 6.7 m/s
        assert row[P.WPGT] == 67.7  # ffx 18.8 m/s

    def test_pressure_reduced_to_sea_level(self, df):
        # p_mittel 994.7 hPa at 198 m and -4.2 °C
        assert df.loc[datetime(2026, 1, 11), P.PRES] == pytest.approx(1020.0, abs=0.2)

    def test_sunshine_from_hours(self, df):
        assert df.loc[datetime(2026, 1, 11), P.TSUN] == 204  # so_h 3.4 h

    def test_daily_sum_in_mjm2(self, df):
        assert df.loc[datetime(2026, 1, 11), P.SGHI] == 5.14  # cglo_j 514 J/cm²
        assert df.loc[datetime(2026, 1, 9), P.SGHI] == 1.23  # cglo_j 123 J/cm²

    def test_cloud_cover_from_percent(self, df):
        assert df.loc[datetime(2026, 1, 9), P.CLDC] == 8  # bewm_mittel 100/100
        assert df.loc[datetime(2026, 1, 11), P.CLDC] == 7  # bewm_mittel 93/100


class TestGsaMonthly:
    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        parameters = [
            P.TEMP,
            P.TXMN,
            P.TXMX,
            P.TMIN,
            P.TMAX,
            P.RHUM,
            P.PRCP,
            P.WSPD,
            P.PRES,
            P.TSUN,
            P.CLDC,
            P.SGHI,
        ]
        return fetch(
            monkeypatch,
            monthly,
            "klima-v2-1m_5904.json",
            WIEN,
            parameters,
            datetime(2026, 1, 1),
            datetime(2026, 3, 1),
        )

    def test_temperatures(self, df):
        row = df.loc[datetime(2026, 1, 1)]
        assert row[P.TEMP] == -1.2  # tl_mittel
        assert row[P.TMAX] == 0.9  # tlmax_mittel: mean of daily maxima
        assert row[P.TMIN] == -2.9  # tlmin_mittel: mean of daily minima
        assert row[P.TXMX] == 7.8  # tlmax: absolute maximum
        assert row[P.TXMN] == -8.7  # tlmin: absolute minimum

    def test_precipitation_in_mm(self, df):
        assert df.loc[datetime(2026, 2, 1), P.PRCP] == 47

    def test_sunshine_from_hours(self, df):
        assert df.loc[datetime(2026, 1, 1), P.TSUN] == 3300  # so_h 55 h

    def test_monthly_sum_in_mjm2(self, df):
        assert df.loc[datetime(2026, 1, 1), P.SGHI] == 98.1  # cglo_j 9810 J/cm²
        assert df.loc[datetime(2026, 2, 1), P.SGHI] == 152.23  # cglo_j 15223 J/cm²

    def test_wind_from_ms(self, df):
        assert df.loc[datetime(2026, 1, 1), P.WSPD] == 11.9  # vv_mittel 3.3 m/s

    def test_pressure_reduced_to_sea_level(self, df):
        # p 986.6 hPa at 198 m and -1.2 °C
        assert df.loc[datetime(2026, 1, 1), P.PRES] == pytest.approx(1011.4, abs=0.2)

    def test_cloud_cover_from_percent(self, df):
        assert df.loc[datetime(2026, 1, 1), P.CLDC] == 6  # bewm_mittel 79/100


class TestGsaSynop:
    @pytest.fixture
    def df(self, monkeypatch) -> pd.DataFrame:
        parameters = [P.TEMP, P.PRES, P.RHUM, P.WSPD, P.WPGT, P.WDIR, P.PRCP, P.CLDC]
        return fetch(
            monkeypatch,
            synop,
            "synop-v1-1h_11035.json",
            WIEN,
            parameters,
            datetime(2026, 11, 2, 6),
            datetime(2026, 11, 2, 12),
        )

    def test_temperature(self, df):
        assert df.loc[datetime(2026, 11, 2, 6), P.TEMP] == 7.5

    def test_wind_from_ms(self, df):
        assert df.loc[datetime(2026, 11, 2, 7), P.WSPD] == 18.0  # ff 5 m/s

    def test_pressure_reduced_to_sea_level(self, df):
        # Pg 1001.9 hPa at 198 m and 7.5 °C
        assert df.loc[datetime(2026, 11, 2, 6), P.PRES] == pytest.approx(
            1026.3, abs=0.2
        )

    def test_cloud_cover_in_oktas(self, df):
        assert df.loc[datetime(2026, 11, 2, 6), P.CLDC] == 8  # N (code = okta)

    def test_precipitation_only_one_hour_totals(self, df):
        prcp = df[P.PRCP]
        assert prcp[datetime(2026, 11, 2, 10)] == 0.0  # tr 5: one hour, trace
        assert prcp[datetime(2026, 11, 2, 11)] == 0.5  # tr 5: one hour
        assert pd.isna(prcp[datetime(2026, 11, 2, 12)])  # tr 1: 6-hour total
        assert "tr" not in df.columns

    def test_no_precipitation_is_dry(self, df):
        # RRR -1 is "no precipitation" (API metadata), not a missing report
        assert df.loc[datetime(2026, 11, 2, 6), P.PRCP] == 0.0


class TestGsaSynopHourlyPrecipitation:
    """RRR and tr cases that aren't in the fixture"""

    @staticmethod
    def get(rrr: list[float], tr: list[float] | None) -> list[float]:
        period = pd.Series(tr, dtype=float) if tr is not None else None
        prcp = synop.get_hourly_precipitation(pd.Series(rrr, dtype=float), period)
        return prcp.tolist()

    def test_dry_and_trace_periods_are_dry_hours(self):
        # A dry (or trace) 6- or 12-hour period: its last hour was dry too
        assert self.get([-1, 0, -1], [1, 2, 5]) == [0.0, 0.0, 0.0]

    def test_longer_totals_are_missing(self):
        result = self.get([2.5, 7.0], [1, 2])
        assert all(pd.isna(value) for value in result)

    def test_without_period(self):
        # Without tr, only dry periods are known
        result = self.get([-1, 0, 1.2], None)
        assert result[:2] == [0.0, 0.0]
        assert pd.isna(result[2])

    def test_without_period_in_response(self, monkeypatch):
        # A response without tr must keep the other parameters
        monkeypatch.setattr(
            synop.network_service,
            "get",
            lambda url, **kwargs: fixture_response(GSA / "synop-v1-1h_11035.json"),
        )
        df = synop.get_data(
            "11035",
            198,
            ["T", "RRR"],
            datetime(2026, 11, 2, 6),
            datetime(2026, 11, 2, 12),
        )
        assert df is not None
        assert df.loc[datetime(2026, 11, 2, 6), P.TEMP] == 7.5
        assert df.loc[datetime(2026, 11, 2, 6), P.PRCP] == 0.0
        assert pd.isna(df.loc[datetime(2026, 11, 2, 11), P.PRCP])
