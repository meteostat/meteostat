from dataclasses import replace
from datetime import UTC, date, datetime, timedelta

import pytest

from meteostat_api.core import caching
from meteostat_api.core.caching import DAY, HOUR
from meteostat_api.core.catalog import Granularity

# Browsers keep responses for a day, shared caches for 30 days
LONG = "public, max-age=86400, s-maxage=2592000"
NOW = datetime(2024, 6, 15, 12, tzinfo=UTC)


@pytest.mark.parametrize(
    "granularity, end, expected",
    [
        (Granularity.HOURLY, NOW, 2 * HOUR),
        (Granularity.HOURLY, NOW - timedelta(days=2), 2 * HOUR),
        (Granularity.HOURLY, NOW - timedelta(days=10), DAY),
        (Granularity.HOURLY, NOW - timedelta(days=100), 7 * DAY),
        (Granularity.HOURLY, NOW - timedelta(days=400), 30 * DAY),
        (Granularity.DAILY, date(2024, 6, 14), 2 * HOUR),
        (Granularity.DAILY, date(2024, 6, 1), DAY),
        (Granularity.DAILY, date(2024, 1, 1), 7 * DAY),
        (Granularity.DAILY, date(2023, 1, 1), 30 * DAY),
        (Granularity.MONTHLY, None, DAY),
        (Granularity.MONTHLY, date(2024, 5, 31), DAY),
        (Granularity.MONTHLY, date(2023, 12, 31), 7 * DAY),
        (Granularity.MONTHLY, date(2020, 12, 31), 30 * DAY),
        (Granularity.ANNUAL, None, 7 * DAY),
        (Granularity.ANNUAL, date(2020, 12, 31), 30 * DAY),
    ],
)
def test_timeseries(granularity, end, expected):
    assert caching.timeseries(granularity, end, NOW) == expected


def test_normals():
    assert caching.normals(2020, NOW) == 30 * DAY
    # Data of the last year may still be corrected
    assert caching.normals(2023, NOW) == 7 * DAY


def _cache_control(client, url: str) -> str | None:
    return client.get(url).headers.get("cache-control")


@pytest.mark.parametrize(
    "url, expected",
    [
        ("/parameters", "public, max-age=86400"),
        ("/providers", "public, max-age=86400"),
        ("/stations?q=frankfurt", "public, max-age=86400"),
        ("/stations/10637", "public, max-age=86400"),
        ("/stations/10637/inventory", "public, max-age=21600"),
        (
            "/stations/10637/hourly?start=2024-01-01&end=2024-01-02",
            LONG,
        ),
        (
            "/stations/10637/daily?start=2024-01-01&end=2024-01-02",
            LONG,
        ),
        ("/stations/10637/monthly", "public, max-age=86400"),
        ("/stations/10637/annual", "public, max-age=86400, s-maxage=604800"),
        ("/stations/10637/normals", LONG),
        (
            "/point/daily?lat=50.11&lon=8.68&start=2024-01-01&end=2024-01-02",
            LONG,
        ),
        ("/point/normals?lat=50.11&lon=8.68", LONG),
        ("/health", "no-store"),
        ("/stations/00000", "no-store"),
        ("/stations?limit=1000", "no-store"),
    ],
)
def test_cache_control(client, url, expected):
    assert _cache_control(client, url) == expected


def test_recent_data_short_cache(client):
    today = datetime.now(UTC).date()
    url = f"/stations/10637/hourly?start={today - timedelta(days=1)}&end={today}"

    assert _cache_control(client, url) == "public, max-age=7200"


@pytest.mark.parametrize("path", ["daily?start=2024-01-01&end=2024-01-02", "normals"])
def test_incomplete_data_short_cache(client, sources, monkeypatch, path):
    station = sources.timeseries.station
    monkeypatch.setattr(
        sources.timeseries,
        "station",
        lambda *args: replace(station(*args), incomplete=True),
    )

    url = f"/stations/10637/{path}"
    assert _cache_control(client, url) == "public, max-age=300"
