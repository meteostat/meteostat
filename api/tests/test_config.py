import meteostat as ms
import pytest

from meteostat_api.config import Settings


def test_defaults():
    settings = Settings.from_env({})

    assert settings.hourly_max_days == 30
    assert settings.daily_max_days == 3660
    assert settings.normals_min_years == 10
    assert settings.point_radius == 100000
    assert settings.point_stations == 10
    assert settings.point_candidates == 30
    assert settings.point_lapse_rate == 6.5
    assert not hasattr(settings, "point_distance_threshold")
    assert settings.point_elevation_weight == 300.0
    assert settings.point_power == 1.5
    assert settings.mcp is True


def test_from_env():
    settings = Settings.from_env(
        {
            "MS_API_HOURLY_MAX_DAYS": "60",
            "MS_API_POINT_POWER": "3",
            "MS_API_MCP": "false",
            "MS_API_UNKNOWN": "1",
            "MS_API_DAILY_MAX_DAYS": "",
        }
    )

    assert settings.hourly_max_days == 60
    assert settings.point_power == 3.0
    assert settings.mcp is False
    assert settings.daily_max_days == 3660


@pytest.mark.parametrize(
    "environ",
    [
        {"MS_API_HOURLY_MAX_DAYS": "abc"},
        {"MS_API_HOURLY_MAX_DAYS": "0"},
        {"MS_API_POINT_CANDIDATES": "0"},
        {"MS_API_POINT_STATIONS": "11"},
        {"MS_API_POINT_RADIUS": "-1"},
        {"MS_API_MCP": "maybe"},
        {"MS_API_POINT_POWER": "nan"},
        {"MS_API_POINT_LAPSE_RATE": "inf"},
    ],
)
def test_invalid_values(environ):
    with pytest.raises(ValueError):
        Settings.from_env(environ)


def test_point_stations_limit(monkeypatch):
    """The library's limit of 10 stations applies unless it is disabled"""
    environ = {"MS_API_POINT_STATIONS": "12"}
    assert Settings.from_env({"MS_API_POINT_STATIONS": "10"}).point_stations == 10

    monkeypatch.setattr(ms.config, "block_large_requests", False)
    assert Settings.from_env(environ).point_stations == 12
