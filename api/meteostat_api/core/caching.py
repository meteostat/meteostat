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
# Climate normals: long-term averages of past data
NORMALS = 7 * DAY

# Time series by granularity: (recent data, data of the last weeks, older data)
# Recent data is completed with real-time observations and model data, which
# change often. Data of the last weeks may still be validated and corrected.
TIMESERIES = {
    Granularity.HOURLY: (10 * MINUTE, HOUR, DAY),
    Granularity.DAILY: (HOUR, 6 * HOUR, DAY),
    Granularity.MONTHLY: (6 * HOUR, 6 * HOUR, DAY),
    Granularity.ANNUAL: (DAY, DAY, DAY),
}

# How far back data counts as recent, and as data of the last weeks
RECENT = timedelta(days=3)
LAST_WEEKS = timedelta(days=35)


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
    recent, last_weeks, older = TIMESERIES[granularity]
    end_time = _as_datetime(end)
    if end_time is None or end_time >= now - RECENT:
        return recent
    if end_time >= now - LAST_WEEKS:
        return last_weeks
    return older
