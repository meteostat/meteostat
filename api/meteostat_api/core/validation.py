"""
Argument validation

HTTP query parameters and MCP tool arguments go through the same functions,
so both interfaces accept the same values and report the same errors. List
values can be given as a comma-separated string (HTTP) or as a list (MCP).
"""

import calendar
import re
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from functools import cache
from zoneinfo import ZoneInfo, available_timezones

from meteostat_api.core.catalog import (
    PARAMETERS,
    Granularity,
    Units,
    allowed_parameters,
)
from meteostat_api.core.errors import ValidationError

ListValue = str | Sequence[str] | None

DATE_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}$")
MONTH_PATTERN = re.compile(r"^\d{4}-\d{2}$")
YEAR_PATTERN = re.compile(r"^\d{4}$")
# A datetime must start with a YYYY-MM-DD date: fromisoformat() also accepts
# compact (20240102) and week dates (2024-W01-1), which would be read as
# midnight instead of a whole day
DATETIME_PATTERN = re.compile(r"^\d{4}-\d{2}-\d{2}[T ]")


def as_list(
    value: ListValue, name: str = "value", max_items: int | None = None
) -> list[str] | None:
    """
    Split a comma-separated string or clean a list of strings

    Returns None if no value is given. Removes blanks and duplicates. Raises
    a ValidationError once there are more than ``max_items`` distinct items,
    without processing the rest.
    """
    if value is None:
        return None
    items = value.split(",") if isinstance(value, str) else value
    result: list[str] = []
    seen: set[str] = set()
    for item in items:
        item = str(item).strip()
        if item and item not in seen:
            seen.add(item)
            result.append(item)
            if max_items is not None and len(result) > max_items:
                raise ValidationError.param(
                    name, f"'{name}' must not have more than {max_items} items"
                )
    return result


def _allowed(values: Sequence[str]) -> str:
    return ", ".join(values)


def parameters(value: ListValue, granularity: Granularity) -> list[str]:
    """
    Validate the requested meteorological parameters

    Defaults to the parameters of the granularity, in their canonical order,
    without the calculated ones.
    """
    allowed = allowed_parameters(granularity)
    requested = as_list(value, "parameters", len(allowed))
    if requested is None:
        return list(PARAMETERS[granularity])
    if not requested:
        raise ValidationError.param("parameters", "'parameters' must not be empty")
    for parameter in requested:
        if parameter not in allowed:
            raise ValidationError.param(
                "parameters",
                f"Invalid parameter '{parameter}' for {granularity} data. "
                f"Allowed values: {_allowed(allowed)}",
            )
    return requested


def units(value: str | Units | None) -> Units:
    """
    Validate the unit system
    """
    if value is None:
        return Units.METRIC
    try:
        return Units(str(value).strip().lower())
    except ValueError:
        raise ValidationError.param(
            "units",
            f"Invalid unit system '{value}'. Allowed values: "
            f"{_allowed([u.value for u in Units])}",
        ) from None


@cache
def _timezones() -> frozenset[str]:
    return frozenset(available_timezones())


def timezone(value: str | None) -> str:
    """
    Validate an IANA time zone, e.g. ``Europe/Berlin`` (default: ``UTC``)
    """
    if value is None or value.strip() == "":
        return "UTC"
    value = value.strip()
    if value in ("UTC", "Etc/UTC") or value in _timezones():
        return value
    raise ValidationError.param(
        "timezone",
        f"Invalid time zone '{value}'. Use an IANA time zone, e.g. Europe/Berlin",
    )


def fields(value: ListValue, allowed: Sequence[str]) -> list[str] | None:
    """
    Validate a list of fields to include in a response
    """
    requested = as_list(value, "fields", len(allowed))
    if requested is None:
        return None
    if not requested:
        raise ValidationError.param("fields", "'fields' must not be empty")
    for field in requested:
        if field not in allowed:
            raise ValidationError.param(
                "fields",
                f"Invalid field '{field}'. Allowed values: {_allowed(allowed)}",
            )
    return requested


def _required(name: str, granularity: Granularity) -> ValidationError:
    return ValidationError.param(name, f"'{name}' is required for {granularity} data")


def _invalid(name: str, value: object, expected: str) -> ValidationError:
    return ValidationError.param(
        name, f"Invalid value '{value}' for '{name}'. Expected {expected}"
    )


def _order(start: object, end: object) -> None:
    if end < start:  # type: ignore[operator]
        raise ValidationError.param("end", "'end' must not be before 'start'")


def _datetime(value: str, name: str, tz: ZoneInfo, is_end: bool) -> datetime:
    """
    Parse an ISO 8601 date or datetime in a time zone
    """
    text = value.strip()
    if DATE_PATTERN.match(text):
        try:
            day = date.fromisoformat(text)
        except ValueError:
            raise _invalid(name, value, "an ISO 8601 date or datetime") from None
        return datetime.combine(day, time(23, 59, 59) if is_end else time(0), tzinfo=tz)
    try:
        if not DATETIME_PATTERN.match(text):
            raise ValueError
        parsed = datetime.fromisoformat(text)
    except ValueError:
        raise _invalid(
            name,
            value,
            "an ISO 8601 date or datetime, e.g. 2024-01-01 or 2024-01-01T12:00",
        ) from None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=tz)
    return parsed.astimezone(tz)


@dataclass(frozen=True)
class Period:
    """
    A validated date range

    Hourly: aware datetimes in the requested time zone. Daily, monthly and
    annual: dates (monthly and annual: first day of the start month or year,
    last day of the end month or year). Normals: years. ``None`` means open.
    """

    start: datetime | date | int | None
    end: datetime | date | int | None


def hourly_period(
    start: str | None, end: str | None, tz_name: str, max_days: int
) -> Period:
    """
    Validate the date range of hourly data (``end`` inclusive)
    """
    if not start:
        raise _required("start", Granularity.HOURLY)
    if not end:
        raise _required("end", Granularity.HOURLY)
    tz = ZoneInfo(tz_name)
    start_dt = _datetime(start, "start", tz, is_end=False)
    end_dt = _datetime(end, "end", tz, is_end=True)
    # Compare in UTC: within one time zone, Python compares wall times, which
    # repeat when the clocks go back
    start_utc, end_utc = start_dt.astimezone(UTC), end_dt.astimezone(UTC)
    _order(start_utc, end_utc)
    # Whole days count as such, also if the clocks go back in between (one hour more)
    whole_days = DATE_PATTERN.match(start.strip()) and DATE_PATTERN.match(end.strip())
    length = end_dt - start_dt if whole_days else end_utc - start_utc
    if length > timedelta(days=max_days):
        raise ValidationError.param(
            "end", f"The date range must not exceed {max_days} days for hourly data"
        )
    return Period(start_dt, end_dt)


def _date(value: str, name: str) -> date:
    text = value.strip()
    if not DATE_PATTERN.match(text):
        raise _invalid(name, value, "a date as YYYY-MM-DD")
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise _invalid(name, value, "a date as YYYY-MM-DD") from None


def daily_period(start: str | None, end: str | None, max_days: int) -> Period:
    """
    Validate the date range of daily data (``end`` inclusive)
    """
    if not start:
        raise _required("start", Granularity.DAILY)
    if not end:
        raise _required("end", Granularity.DAILY)
    start_date = _date(start, "start")
    end_date = _date(end, "end")
    _order(start_date, end_date)
    if (end_date - start_date).days + 1 > max_days:
        raise ValidationError.param(
            "end", f"The date range must not exceed {max_days} days for daily data"
        )
    return Period(start_date, end_date)


def _month(value: str, name: str, is_end: bool) -> date:
    text = value.strip()
    if not MONTH_PATTERN.match(text):
        raise _invalid(name, value, "a month as YYYY-MM")
    year, month = int(text[:4]), int(text[5:])
    if not 1 <= month <= 12 or year < 1:
        raise _invalid(name, value, "a month as YYYY-MM")
    if not is_end:
        return date(year, month, 1)
    return date(year, month, calendar.monthrange(year, month)[1])


def monthly_period(start: str | None, end: str | None) -> Period:
    """
    Validate the date range of monthly data (``end`` inclusive, both optional)
    """
    start_date = _month(start, "start", is_end=False) if start else None
    end_date = _month(end, "end", is_end=True) if end else None
    if start_date and end_date:
        _order(start_date, end_date)
    return Period(start_date, end_date)


def _year(value: int | str, name: str) -> int:
    text = str(value).strip()
    if not YEAR_PATTERN.match(text) or int(text) < 1000:
        raise _invalid(name, value, "a year as YYYY")
    return int(text)


def annual_period(start: str | None, end: str | None) -> Period:
    """
    Validate the date range of annual data (``end`` inclusive, both optional)
    """
    start_date = date(_year(start, "start"), 1, 1) if start else None
    end_date = date(_year(end, "end"), 12, 31) if end else None
    if start_date and end_date:
        _order(start_date, end_date)
    return Period(start_date, end_date)


def normals_period(start: int | str | None, end: int | str | None) -> Period:
    """
    Validate the period of climate normals (years, ``end`` inclusive)

    Without ``start`` and ``end``, the library's default reference period
    applies.
    """
    if start is None and end is None:
        return Period(None, None)
    if start is None or end is None:
        missing = "start" if start is None else "end"
        raise ValidationError.param(
            missing, "'start' and 'end' must be given together for climate normals"
        )
    start_year = _year(start, "start")
    end_year = _year(end, "end")
    _order(start_year, end_year)
    return Period(start_year, end_year)


def latitude(value: float | None, name: str = "lat") -> float | None:
    """
    Validate a latitude (-90 to 90)
    """
    if value is None:
        return None
    if not -90 <= value <= 90:
        raise ValidationError.param(
            name, f"Invalid value '{value}' for '{name}'. Must be between -90 and 90"
        )
    return float(value)


def longitude(value: float | None, name: str = "lon") -> float | None:
    """
    Validate a longitude (-180 to 180)
    """
    if value is None:
        return None
    if not -180 <= value <= 180:
        raise ValidationError.param(
            name,
            f"Invalid value '{value}' for '{name}'. Must be between -180 and 180",
        )
    return float(value)


def integer(
    value: int | None,
    name: str,
    default: int,
    minimum: int | None = None,
    maximum: int | None = None,
) -> int:
    """
    Validate an integer within limits
    """
    if value is None:
        return default
    if minimum is not None and value < minimum:
        raise ValidationError.param(
            name, f"Invalid value '{value}' for '{name}'. Must be at least {minimum}"
        )
    if maximum is not None and value > maximum:
        raise ValidationError.param(
            name, f"Invalid value '{value}' for '{name}'. Must be at most {maximum}"
        )
    return int(value)
