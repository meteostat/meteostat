from datetime import UTC, date, datetime, timedelta
from zoneinfo import ZoneInfo

import pytest

from meteostat_api.core import validation
from meteostat_api.core.catalog import (
    PARAMETERS,
    Granularity,
    Units,
    allowed_parameters,
)
from meteostat_api.core.errors import ValidationError


def _error(fn, *args, **kwargs) -> ValidationError:
    with pytest.raises(ValidationError) as info:
        fn(*args, **kwargs)
    return info.value


def test_as_list():
    assert validation.as_list(None) is None
    assert validation.as_list("temp, prcp,,temp") == ["temp", "prcp"]
    assert validation.as_list(["temp", " prcp "]) == ["temp", "prcp"]


def test_as_list_too_many_items():
    assert validation.as_list("a,b,a,a", max_items=2) == ["a", "b"]
    error = _error(validation.as_list, "a,b,c", "fields", 2)
    assert error.detail == "'fields' must not have more than 2 items"


def test_parameters_too_many():
    allowed = allowed_parameters(Granularity.HOURLY)
    error = _error(
        validation.parameters, [f"x{i}" for i in range(100_000)], Granularity.HOURLY
    )
    assert error.detail == (
        f"'parameters' must not have more than {len(allowed)} items"
    )


def test_parameters_default():
    assert (
        validation.parameters(None, Granularity.DAILY) == PARAMETERS[Granularity.DAILY]
    )


def test_parameters():
    assert validation.parameters("prcp,temp", Granularity.HOURLY) == ["prcp", "temp"]
    assert validation.parameters(["tmax"], Granularity.NORMALS) == ["tmax"]


def test_parameters_invalid():
    error = _error(validation.parameters, "temp,tmin", Granularity.HOURLY)

    assert error.detail.startswith("Invalid parameter 'tmin' for hourly data")
    assert "Allowed values: temp, rhum" in error.detail
    assert error.invalid_params[0].name == "parameters"


def test_parameters_empty():
    assert _error(validation.parameters, " , ", Granularity.DAILY)


def test_units():
    assert validation.units(None) is Units.METRIC
    assert validation.units("Imperial") is Units.IMPERIAL
    error = _error(validation.units, "scientific")
    assert error.detail == (
        "Invalid unit system 'scientific'. Allowed values: si, metric, imperial"
    )


def test_timezone():
    assert validation.timezone(None) == "UTC"
    assert validation.timezone("Europe/Berlin") == "Europe/Berlin"
    assert _error(validation.timezone, "Mars/Olympus").invalid_params[0].name == (
        "timezone"
    )


def test_fields():
    assert validation.fields(None, ["id", "name"]) is None
    assert validation.fields("name", ["id", "name"]) == ["name"]
    assert "Invalid field 'foo'" in _error(validation.fields, "foo", ["id"]).detail


def test_hourly_period_dates():
    period = validation.hourly_period("2024-01-01", "2024-01-02", "Europe/Berlin", 30)
    tz = ZoneInfo("Europe/Berlin")

    assert period.start == datetime(2024, 1, 1, tzinfo=tz)
    assert period.end == datetime(2024, 1, 2, 23, 59, 59, tzinfo=tz)


def test_hourly_period_datetimes():
    period = validation.hourly_period(
        "2024-01-01T06:00", "2024-01-01T12:00:00Z", "Europe/Berlin", 30
    )

    assert period.start.hour == 6
    assert period.end.hour == 13
    assert period.end.utcoffset().total_seconds() == 3600


def test_hourly_period_daylight_saving():
    # 00:45 to 01:15 UTC, the clocks go back at 01:00 UTC (02:45+02:00 to 02:15+01:00)
    period = validation.hourly_period(
        "2024-10-27T00:45Z", "2024-10-27T01:15Z", "Europe/Berlin", 30
    )
    assert period.end.astimezone(UTC) - period.start.astimezone(UTC) == timedelta(
        minutes=30
    )
    # 30 days and 50 minutes, but only 29 days and 23:50 hours of wall time
    error = _error(
        validation.hourly_period,
        "2024-10-27T00:30Z",
        "2024-11-26T01:20Z",
        "Europe/Berlin",
        30,
    )
    assert error.detail == "The date range must not exceed 30 days for hourly data"


def test_hourly_period_whole_days():
    # 30 local days with the end of daylight saving time are 30 days and one hour
    period = validation.hourly_period("2026-10-01", "2026-10-30", "Europe/Berlin", 30)
    assert (period.start.day, period.end.day) == (1, 30)
    error = _error(
        validation.hourly_period, "2026-10-01", "2026-10-31", "Europe/Berlin", 30
    )
    assert error.detail == "The date range must not exceed 30 days for hourly data"


def test_hourly_period_required():
    assert (
        _error(validation.hourly_period, None, "2024-01-01", "UTC", 30).detail
        == "'start' is required for hourly data"
    )
    assert _error(validation.hourly_period, "2024-01-01", "", "UTC", 30)


def test_hourly_period_maximum():
    assert validation.hourly_period("2024-01-01", "2024-01-30", "UTC", 30)
    error = _error(validation.hourly_period, "2024-01-01", "2024-01-31", "UTC", 30)

    assert error.detail == "The date range must not exceed 30 days for hourly data"


def test_hourly_period_invalid():
    assert _error(validation.hourly_period, "yesterday", "2024-01-01", "UTC", 30)
    assert _error(validation.hourly_period, "2024-02-30", "2024-03-01", "UTC", 30)
    # Compact and week dates would otherwise be read as midnight
    assert _error(validation.hourly_period, "2024-01-01", "20240102", "UTC", 30)
    assert _error(validation.hourly_period, "2024-01-01", "2024-W01-2", "UTC", 30)
    assert _error(validation.hourly_period, "20240101T06:00", "2024-01-02", "UTC", 30)
    error = _error(validation.hourly_period, "2024-01-02", "2024-01-01", "UTC", 30)
    assert error.detail == "'end' must not be before 'start'"


def test_daily_period():
    period = validation.daily_period("2024-01-01", "2024-12-31", 3650)

    assert period == validation.Period(date(2024, 1, 1), date(2024, 12, 31))


def test_daily_period_invalid():
    assert _error(validation.daily_period, "2024-01-01T00:00", "2024-01-02", 10)
    assert _error(validation.daily_period, "20240101", "2024-01-02", 10)
    assert _error(validation.daily_period, "2024-01-01", None, 10)
    assert _error(validation.daily_period, "2024-01-01", "2024-01-11", 10)
    assert validation.daily_period("2024-01-01", "2024-01-10", 10)


def test_monthly_period():
    assert validation.monthly_period("2024-02", "2024-02") == validation.Period(
        date(2024, 2, 1), date(2024, 2, 29)
    )
    assert validation.monthly_period(None, "2023-12").end == date(2023, 12, 31)
    assert validation.monthly_period(None, None) == validation.Period(None, None)
    assert validation.monthly_period(None, "9999-12").end == date(9999, 12, 31)


def test_monthly_period_invalid():
    assert _error(validation.monthly_period, "2024-13", None)
    assert _error(validation.monthly_period, "2024-01-01", None)
    assert _error(validation.monthly_period, "2024-03", "2024-02")


def test_normals_period():
    assert validation.normals_period(None, None) == validation.Period(None, None)
    assert validation.normals_period("1961", 1990) == validation.Period(1961, 1990)


def test_normals_period_invalid():
    assert _error(validation.normals_period, 1961, None)
    assert _error(validation.normals_period, "61", "1990")
    assert _error(validation.normals_period, 1990, 1961)
