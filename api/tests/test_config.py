import pytest

from meteostat_api.config import LATEST_MAX_AGE_LIMIT, Settings


def test_defaults():
    settings = Settings.from_env({})

    assert settings.hourly_max_days == 30
    assert settings.daily_max_days == 3650
    assert settings.latest_max_age == 10800
    assert settings.normals_min_years == 10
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
    assert settings.daily_max_days == 3650


def test_latest_max_age_is_capped():
    settings = Settings.from_env({"MS_API_LATEST_MAX_AGE": "999999"})

    assert settings.latest_max_age == LATEST_MAX_AGE_LIMIT


@pytest.mark.parametrize(
    "environ",
    [
        {"MS_API_HOURLY_MAX_DAYS": "abc"},
        {"MS_API_HOURLY_MAX_DAYS": "0"},
        {"MS_API_POINT_RADIUS": "-1"},
        {"MS_API_MCP": "maybe"},
        {"MS_API_POINT_POWER": "nan"},
        {"MS_API_POINT_LAPSE_RATE": "inf"},
    ],
)
def test_invalid_values(environ):
    with pytest.raises(ValueError):
        Settings.from_env(environ)
