"""
Meteostat's own data (hourly, daily, monthly) and its aggregations

Fixtures: real Meteostat bulk files of Frankfurt/Main (10637), trimmed to
2024-01-01 (hourly), January 2024 (daily) and 2024 (monthly), see
tests/fixtures/providers/README.md.

The files are in Meteostat's units: the providers must pass the values
through unchanged. The derived providers aggregate hourly to daily and daily
to monthly data (means, sums, extremes); the expected values were computed
from the fixtures independently of the providers.

The code is licensed under the MIT license.
"""

from datetime import datetime

import pandas as pd
import pytest

from meteostat.enumerations import Parameter as P
from meteostat.providers.meteostat import (
    daily,
    daily_derived,
    hourly,
    monthly,
    monthly_derived,
)
from meteostat.typing import ProviderRequest
import meteostat as ms

from .conftest import FIXTURES

METEOSTAT = FIXTURES / "meteostat"


@pytest.fixture(autouse=True)
def local_files(monkeypatch):
    monkeypatch.setattr(
        hourly, "ENDPOINT", str(METEOSTAT / "hourly" / "{year}" / "{station}.csv.gz")
    )
    monkeypatch.setattr(
        daily, "ENDPOINT", str(METEOSTAT / "daily" / "{year}" / "{station}.csv.gz")
    )
    monkeypatch.setattr(
        monthly, "ENDPOINT", str(METEOSTAT / "monthly" / "{station}.csv.gz")
    )


def values(df: pd.DataFrame, time: datetime) -> pd.Series:
    """Values at a time (the data is indexed by time and source)"""
    rows = df.xs(time, level="time")
    return rows.bfill().iloc[0]


def test_hourly_values_unchanged():
    row = values(hourly.get_df("10637", 2024), datetime(2024, 1, 1, 0))
    assert row[P.TEMP] == 7.0
    assert row[P.RHUM] == 79
    assert row[P.WSPD] == 22.3
    assert row[P.WPGT] == 32.0
    assert row[P.PRES] == 1006.4
    assert row[P.CLDC] == 8


def test_daily_values_unchanged():
    row = values(daily.get_df("10637", 2024), datetime(2024, 1, 1))
    assert row[P.TEMP] == 7.3
    assert row[P.TMIN] == 6.0
    assert row[P.TMAX] == 8.5
    assert row[P.PRCP] == 8.8
    assert row[P.WSPD] == 25.6
    assert row[P.WPGT] == 49.7
    assert row[P.PRES] == 1010.1
    assert row[P.TSUN] == 30


def test_monthly_values_unchanged():
    row = values(monthly.get_df("10637"), datetime(2024, 1, 1))
    assert row[P.TEMP] == 2.4
    assert row[P.TXMN] == -9.9
    assert row[P.TXMX] == 14.5
    assert row[P.PRCP] == 50.8
    assert row[P.TSUN] == 4458


class FakeTimeSeries:
    """Result of ms.hourly() / ms.daily(): fetch() with values and sources"""

    def __init__(self, df: pd.DataFrame):
        self.df = df

    def fetch(self, **kwargs) -> pd.DataFrame:
        return self.df


def with_sources(path, time_columns: list[str]) -> pd.DataFrame:
    df = pd.read_csv(path, compression="gzip")
    df["time"] = pd.to_datetime(df[time_columns])
    return df.drop(columns=time_columns).set_index("time")


def test_daily_from_hourly(monkeypatch):
    hourly_df = with_sources(
        METEOSTAT / "hourly" / "2024" / "10637.csv.gz", ["year", "month", "day", "hour"]
    )
    monkeypatch.setattr(
        daily_derived, "hourly", lambda *args, **kwargs: FakeTimeSeries(hourly_df)
    )
    parameters = [
        P.TEMP,
        P.TMIN,
        P.TMAX,
        P.RHUM,
        P.PRCP,
        P.SNWD,
        P.WSPD,
        P.WPGT,
        P.PRES,
        P.TSUN,
        P.CLDC,
    ]
    df = daily_derived.fetch(
        ProviderRequest(
            station=ms.Station(id="10637", timezone="UTC"),
            parameters=parameters,
            start=datetime(2024, 1, 1),
            end=datetime(2024, 1, 1, 23),
        )
    )
    assert df is not None
    row = values(df, datetime(2024, 1, 1))
    assert row[P.TEMP] == 7.3  # mean
    assert row[P.TMIN] == 6.3  # minimum
    assert row[P.TMAX] == 8.5  # maximum
    assert row[P.RHUM] == 76.6  # mean
    assert row[P.PRCP] == 0.6  # sum (mm)
    assert row[P.TSUN] == 31  # sum (minutes)
    assert row[P.WSPD] == 25.5  # mean (km/h)
    assert row[P.WPGT] == 50.0  # maximum (km/h)
    assert row[P.PRES] == 1009.1  # mean (hPa)
    assert row[P.CLDC] == 7.4  # mean (okta)
    assert row[P.SNWD] == 0  # maximum (cm)


def test_monthly_from_daily(monkeypatch):
    daily_df = with_sources(
        METEOSTAT / "daily" / "2024" / "10637.csv.gz", ["year", "month", "day"]
    )
    monkeypatch.setattr(
        monthly_derived, "daily", lambda *args, **kwargs: FakeTimeSeries(daily_df)
    )
    parameters = [P.TEMP, P.TMIN, P.TMAX, P.TXMN, P.TXMX, P.PRCP, P.PRES, P.TSUN]
    df = monthly_derived.fetch(
        ProviderRequest(
            station=ms.Station(id="10637"),
            parameters=parameters,
            start=datetime(2024, 1, 1),
            end=datetime(2024, 1, 31),
        )
    )
    assert df is not None
    row = values(df, datetime(2024, 1, 1))
    assert row[P.TEMP] == 2.4  # mean of daily means
    assert row[P.TMIN] == -1.1  # mean of daily minima
    assert row[P.TMAX] == 5.7  # mean of daily maxima
    assert row[P.TXMN] == -9.9  # lowest daily minimum
    assert row[P.TXMX] == 14.5  # highest daily maximum
    assert row[P.PRCP] == 50.8  # sum (mm)
    assert row[P.PRES] == 1020.9  # mean (hPa)
    assert row[P.TSUN] == 4458  # sum (minutes)
