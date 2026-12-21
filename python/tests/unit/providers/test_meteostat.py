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
from pathlib import Path

import pandas as pd
import pytest
import requests

from meteostat.enumerations import Parameter as P
from meteostat.providers.meteostat import (
    daily,
    daily_derived,
    hourly,
    monthly,
    monthly_derived,
    shared,
)
from meteostat.typing import ProviderRequest
import meteostat as ms

from .conftest import FIXTURES

METEOSTAT = FIXTURES / "meteostat"


class FakeNetwork:
    """Serves local files in place of HTTP requests and records the calls"""

    def __init__(self):
        self.calls: list[dict] = []

    def get(self, url, params=None, headers=None, stream=None):
        self.calls.append({"url": url, "headers": headers})
        response = requests.Response()
        response.url = url
        path = Path(url)
        if path.is_file():
            response.status_code = 200
            response._content = path.read_bytes()
        else:
            response.status_code = 404
            response._content = b""
        return response


@pytest.fixture(autouse=True)
def local_files(monkeypatch):
    network = FakeNetwork()
    monkeypatch.setattr(shared, "network_service", network)
    monkeypatch.setattr(
        hourly, "ENDPOINT", str(METEOSTAT / "hourly" / "{year}" / "{station}.csv.gz")
    )
    monkeypatch.setattr(
        daily, "ENDPOINT", str(METEOSTAT / "daily" / "{year}" / "{station}.csv.gz")
    )
    monkeypatch.setattr(
        monthly, "ENDPOINT", str(METEOSTAT / "monthly" / "{station}.csv.gz")
    )
    return network


def test_files_are_loaded_through_network_service(local_files):
    """Requests use the network service (User-Agent, proxies, retries)"""
    hourly.get_df.__wrapped__("10637", 2024)
    daily.get_df.__wrapped__("10637", 2024)
    monthly.get_df.__wrapped__("10637")
    assert [call["url"] for call in local_files.calls] == [
        str(METEOSTAT / "hourly" / "2024" / "10637.csv.gz"),
        str(METEOSTAT / "daily" / "2024" / "10637.csv.gz"),
        str(METEOSTAT / "monthly" / "10637.csv.gz"),
    ]


def test_missing_file_returns_none(caplog):
    """A 404 response means there is no data file: no data, logged as info"""
    with caplog.at_level("INFO", logger="meteostat"):
        assert hourly.get_df.__wrapped__("00000", 2024) is None
    assert any("was not found" in r.message for r in caplog.records)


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


@pytest.mark.parametrize(
    "provider, source, folder, time_columns",
    [
        (daily_derived, "hourly", "hourly", ["year", "month", "day", "hour"]),
        (monthly_derived, "daily", "daily", ["year", "month", "day"]),
    ],
)
def test_derived_skips_parameters_without_aggregation(
    monkeypatch, provider, source, folder, time_columns
):
    """Solar radiation isn't aggregated, but the other parameters still are"""
    source_df = with_sources(METEOSTAT / folder / "2024" / "10637.csv.gz", time_columns)
    monkeypatch.setattr(
        provider, source, lambda *args, **kwargs: FakeTimeSeries(source_df)
    )

    def fetch(parameters):
        return provider.fetch(
            ProviderRequest(
                station=ms.Station(id="10637", timezone="UTC"),
                parameters=parameters,
                start=datetime(2024, 1, 1),
                end=datetime(2024, 1, 31),
            )
        )

    df = fetch([P.TEMP, P.SGHI, P.SDHI])
    assert df is not None
    assert list(df.columns) == [P.TEMP]
    assert df[P.TEMP].notna().any()
    assert fetch([P.SGHI]) is None
