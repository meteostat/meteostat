"""
Units of the MET Norway forecast provider

Fixture: a real Locationforecast 2.0 (compact) response for Oslo, trimmed to a
few time steps (see tests/fixtures/providers/README.md).

MET Norway units: °C, hPa, %, °, m/s, mm. Precipitation and the weather
symbol of "next_1_hours" refer to the hour after the time step; Meteostat's
hourly values refer to the hour up to the time.

The code is licensed under the MIT license.
"""

import logging
from datetime import datetime

import pandas as pd
import pytest
import requests

import meteostat as ms
from meteostat.enumerations import Parameter as P
from meteostat.providers.metno import forecast

from .conftest import FIXTURES, fixture_response


@pytest.fixture
def df(monkeypatch) -> pd.DataFrame:
    monkeypatch.setattr(ms.config, "metno_user_agent", "meteostat-tests")
    monkeypatch.setattr(
        forecast.network_service,
        "get",
        lambda url, **kwargs: fixture_response(FIXTURES / "metno" / "oslo.json"),
    )
    result = forecast.get_df(59.91, 10.75, 10)
    assert result is not None
    return result


def test_temperature_pressure_humidity(df):
    row = df.loc[datetime(2026, 12, 7, 10)]
    assert row[P.TEMP] == -0.2
    assert row[P.PRES] == 1026.9
    assert row[P.RHUM] == 89.9


def test_wind_from_ms(df):
    row = df.loc[datetime(2026, 12, 7, 10)]
    assert row[P.WSPD] == pytest.approx(5.76)  # 1.6 m/s
    assert row[P.WDIR] == 171


def test_cloud_cover_from_percent(df):
    assert df.loc[datetime(2026, 12, 7, 10), P.CLDC] == 8  # 99.9 %
    assert df.loc[datetime(2026, 12, 7, 11), P.CLDC] == 6  # 76.5 %
    assert df.loc[datetime(2026, 12, 7, 12), P.CLDC] == 4  # 49.9 %


def test_precipitation_of_the_hour_up_to_the_time(df):
    # next_1_hours of 03:00 (03-04): 0.2 mm
    assert df.loc[datetime(2026, 12, 9, 4), P.PRCP] == 0.2
    # next_1_hours of 02:00 (02-03): 0.0 mm
    assert df.loc[datetime(2026, 12, 9, 3), P.PRCP] == 0.0
    # The hour before 02:00 isn't in the fixture
    assert pd.isna(df.loc[datetime(2026, 12, 9, 2), P.PRCP])


def test_weather_condition_of_the_hour_up_to_the_time(df):
    assert df.loc[datetime(2026, 12, 9, 4), P.COCO] == 14  # lightsnow
    assert df.loc[datetime(2026, 12, 7, 11), P.COCO] == 3  # cloudy (10-11)


def test_http_error_logs_status_code(monkeypatch, caplog):
    # An error response is falsy (Response.__bool__ is Response.ok)
    response = requests.Response()
    response.status_code = 403
    monkeypatch.setattr(ms.config, "metno_user_agent", "meteostat-tests")
    monkeypatch.setattr(forecast.network_service, "get", lambda url, **kwargs: response)
    with caplog.at_level(logging.WARNING, logger="meteostat"):
        assert forecast.get_df(59.91, 10.75, 10) is None
    assert "(status: 403)" in caplog.text


def test_http_error_without_response(monkeypatch, caplog):
    def get(url, **kwargs):
        raise requests.HTTPError("no response")

    monkeypatch.setattr(ms.config, "metno_user_agent", "meteostat-tests")
    monkeypatch.setattr(forecast.network_service, "get", get)
    with caplog.at_level(logging.WARNING, logger="meteostat"):
        assert forecast.get_df(59.91, 10.75, 10) is None
    assert "(status: unknown)" in caplog.text
