"""
Units of the ERA5-Land provider

ERA5-Land units: K (2 m temperature and dew point), m (precipitation and
snow depth), m of water equivalent (snowfall), m/s (10 m wind components).
Precipitation and snowfall of the ARCO time series are de-accumulated
(hourly amounts).

Fixture: constructed raw values in these units (real ERA5-Land data needs a
Climate Data Store key), see tests/fixtures/providers/README.md.

The code is licensed under the MIT license.
"""

from datetime import datetime

import pandas as pd
import pytest

import meteostat as ms
from meteostat.enumerations import Parameter as P
from meteostat.providers.era5 import hourly as era5
from meteostat.typing import ProviderRequest

from .conftest import FIXTURES

RAW = pd.read_csv(
    FIXTURES / "era5" / "constructed_raw.csv", index_col="time", parse_dates=["time"]
)


@pytest.fixture
def df(monkeypatch) -> pd.DataFrame:
    monkeypatch.setattr(ms.config, "copernicus_cds_api_key", "test")
    monkeypatch.setattr(
        era5, "get_series", lambda lat, lon, raw_var, start, end: RAW[[raw_var]]
    )
    parameters = [P.TEMP, P.DWPT, P.RHUM, P.PRCP, P.SNOW, P.SNWD, P.WDIR, P.WSPD]
    station = ms.Station(id="10637", latitude=50.05, longitude=8.6)
    result = era5.fetch(
        ProviderRequest(
            station=station,
            parameters=parameters,
            start=datetime(2025, 1, 15),
            end=datetime(2025, 1, 15, 23),
        )
    )
    assert result is not None
    return result


def test_temperature_from_kelvin(df):
    row = df.loc[datetime(2025, 1, 15, 12)]
    assert row[P.TEMP] == 10.0  # 283.15 K
    assert row[P.DWPT] == 5.0  # 278.15 K
    assert row[P.RHUM] == pytest.approx(71, abs=1)


def test_precipitation_from_m(df):
    assert df.loc[datetime(2025, 1, 15, 12), P.PRCP] == 1.2  # 0.0012 m


def test_snow(df):
    row = df.loc[datetime(2025, 1, 15, 13)]
    assert row[P.SNWD] == 12.0  # 0.12 m
    # 0.0005 m of water equivalent: 0.5 mm of water is ~0.5 cm of snow (10:1)
    assert row[P.SNOW] == 0.5


def test_wind_from_components(df):
    southwest = df.loc[datetime(2025, 1, 15, 12)]
    assert southwest[P.WSPD] == 18.0  # u 3 m/s, v 4 m/s: 5 m/s
    assert southwest[P.WDIR] == 217  # blowing to the north-east: from the south-west
    east = df.loc[datetime(2025, 1, 15, 13)]
    assert east[P.WSPD] == 18.0  # u -5 m/s
    assert east[P.WDIR] == 90  # blowing to the west: from the east
