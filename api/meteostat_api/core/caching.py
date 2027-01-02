"""
Caching hints

How long responses may be cached, by granularity and by how recent the
requested data is. The HTTP API sends them as ``Cache-Control`` headers.
"""

from datetime import UTC, date, datetime, timedelta

from meteostat_api.core.catalog import Granularity

MINUTE = 60
HOUR = 60 * MINUTE
DAY = 24 * HOUR

# Parameters, providers: change with new library versions only
META = DAY
# Station meta data: the stations file is reloaded weekly
STATIONS = DAY
# Inventories: the inventory file is reloaded daily
INVENTORY = 6 * HOUR
# Data could not be loaded completely, e.g. because of a failed download
INCOMPLETE = 5 * MINUTE

# Time series by granularity: (recent data, data of the last weeks, data of the
# last year, older data)
# Recent data is completed with real-time observations and model data. Later,
# it's validated and corrected, which becomes rare after a year.
TIMESERIES = {
    Granularity.HOURLY: (2 * HOUR, DAY, 7 * DAY, 30 * DAY),
    Granularity.DAILY: (2 * HOUR, DAY, 7 * DAY, 30 * DAY),
    Granularity.MONTHLY: (DAY, DAY, 7 * DAY, 30 * DAY),
    Granularity.ANNUAL: (7 * DAY, 7 * DAY, 7 * DAY, 30 * DAY),
}

# How far back data counts as recent, as data of the last weeks and of the last year
RECENT = timedelta(days=3)
LAST_WEEKS = timedelta(days=35)
LAST_YEAR = timedelta(days=365)


def _as_datetime(value: datetime | date | None) -> datetime | None:
    if value is None:
        return None
    if isinstance(value, datetime):
        return value if value.tzinfo else value.replace(tzinfo=UTC)
    return datetime.combine(value, datetime.max.time(), tzinfo=UTC)


def timeseries(
    granularity: Granularity,
    end: datetime | date | None,
    now: datetime | None = None,
) -> int:
    """
    Cache time of a time series, by the end of the requested period

    Open-ended periods (monthly and annual data without ``end``) count as recent.
    """
    now = now or datetime.now(UTC)
    recent, last_weeks, last_year, older = TIMESERIES[granularity]
    end_time = _as_datetime(end)
    if end_time is None or end_time >= now - RECENT:
        return recent
    if end_time >= now - LAST_WEEKS:
        return last_weeks
    if end_time >= now - LAST_YEAR:
        return last_year
    return older


def normals(end: int, now: datetime | None = None) -> int:
    """
    Cache time of climate normals, by the last year of their period
    """
    return timeseries(Granularity.ANNUAL, date(end, 12, 31), now)
