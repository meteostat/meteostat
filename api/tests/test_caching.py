from datetime import date, datetime, timedelta, timezone

import pytest

from meteostat_api.core import caching
from meteostat_api.core.catalog import Granularity

NOW = datetime(2024, 6, 15, 12, tzinfo=timezone.utc)


@pytest.mark.parametrize(
    "granularity, end, expected",
    [
        (Granularity.HOURLY, NOW, 600),
        (Granularity.HOURLY, NOW - timedelta(days=2), 600),
        (Granularity.HOURLY, NOW - timedelta(days=10), 3600),
        (Granularity.HOURLY, NOW - timedelta(days=100), 86400),
        (Granularity.DAILY, date(2024, 6, 14), 3600),
        (Granularity.DAILY, date(2024, 6, 1), 21600),
        (Granularity.DAILY, date(2023, 1, 1), 86400),
        (Granularity.MONTHLY, None, 21600),
        (Granularity.MONTHLY, date(2024, 5, 31), 21600),
        (Granularity.MONTHLY, date(2020, 12, 31), 86400),
    ],
)
def test_timeseries(granularity, end, expected):
    assert caching.timeseries(granularity, end, NOW) == expected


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
            "public, max-age=86400",
        ),
        (
            "/stations/10637/daily?start=2024-01-01&end=2024-01-02",
            "public, max-age=86400",
        ),
        ("/stations/10637/monthly", "public, max-age=21600"),
        ("/stations/10637/normals", "public, max-age=604800"),
        (
            "/point/daily?lat=50.11&lon=8.68&start=2024-01-01&end=2024-01-02",
            "public, max-age=86400",
        ),
        ("/point/normals?lat=50.11&lon=8.68", "public, max-age=604800"),
        ("/health", "no-store"),
        ("/stations/00000", "no-store"),
        ("/stations?limit=1000", "no-store"),
    ],
)
def test_cache_control(client, url, expected):
    assert _cache_control(client, url) == expected


def test_recent_data_short_cache(client):
    today = datetime.now(timezone.utc).date()
    url = f"/stations/10637/hourly?start={today - timedelta(days=1)}&end={today}"

    assert _cache_control(client, url) == "public, max-age=600"


def test_csv_cache_control(client):
    response = client.get(
        "/stations/10637/daily?start=2024-01-01&end=2024-01-02",
        headers={"Accept": "text/csv"},
    )

    assert response.headers["cache-control"] == "public, max-age=86400"
