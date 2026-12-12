from datetime import datetime, timedelta, timezone

import pytest
from fastmcp.exceptions import ToolError

URL = "/stations/10637/latest"


def _hour(offset: int) -> datetime:
    """
    The next full hour plus an offset in hours
    """
    now = datetime.now(timezone.utc).replace(minute=0, second=0, microsecond=0)
    return now + timedelta(hours=1 + offset)


@pytest.fixture
def observations(sources):
    sources.observations.add(
        "10637",
        {
            _hour(-5): {"temp": (1.0, "metar"), "wspd": (10.0, "metar")},
            _hour(-2): {"temp": (2.0, "metar"), "rhum": (80.0, "dwd_poi")},
            _hour(-1): {"temp": (3.0, "metar"), "rhum": (None, None)},
            _hour(0): {"temp": (4.0, "dwd_poi"), "prcp": (None, None)},
        },
    )
    return sources.observations


def test_latest(client, observations):
    response = client.get(URL)
    body = response.json()

    assert response.status_code == 200
    assert body["data"] == {
        "time": _hour(0).isoformat(),
        "temp": 4.0,
        "rhum": 80,
    }
    assert body["meta"]["units"] == {"temp": "°C", "rhum": "%"}
    assert body["meta"]["attribution"] == "Meteostat, Deutscher Wetterdienst"


def test_latest_sources(client, observations):
    body = client.get(f"{URL}?sources=true&timezone=Asia/Kolkata").json()

    assert body["data"]["sources"] == {
        "temp": {
            "time": _hour(0).astimezone(_kolkata()).isoformat(),
            "source": "dwd_poi",
        },
        "rhum": {
            "time": _hour(-2).astimezone(_kolkata()).isoformat(),
            "source": "dwd_poi",
        },
    }
    assert body["data"]["time"].endswith("+05:30")
    assert list(body["data"])[-1] == "sources"


def _kolkata():
    from zoneinfo import ZoneInfo

    return ZoneInfo("Asia/Kolkata")


def test_latest_parameters_and_units(client, observations):
    body = client.get(f"{URL}?parameters=temp,wspd&units=imperial").json()

    assert body["data"] == {"time": _hour(0).isoformat(), "temp": 39.2}
    assert body["meta"]["units"] == {"temp": "°F"}


def test_latest_max_age(client, observations):
    client.get(URL)
    station, start, end = observations.requests[-1]

    assert station == "10637"
    assert end - start == timedelta(hours=4)


def test_no_recent_data(client):
    response = client.get(URL)

    assert response.status_code == 200
    assert response.json()["data"] is None
    assert response.json()["meta"]["units"] == {}


def test_unknown_station(client):
    assert client.get("/stations/00000/latest").status_code == 404


def test_invalid_parameter(client):
    response = client.get(f"{URL}?parameters=tmin")

    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == "parameters"


async def test_mcp_get_latest_weather(client, mcp_client, observations):
    result = await mcp_client.call_tool(
        "get_latest_weather", {"station": "10637", "sources": True}
    )

    assert result.structured_content == client.get(f"{URL}?sources=true").json()


async def test_mcp_get_latest_weather_without_data(client, mcp_client):
    result = await mcp_client.call_tool("get_latest_weather", {"station": "10637"})

    assert result.structured_content["data"] is None


async def test_mcp_get_latest_weather_unknown_station(mcp_client):
    with pytest.raises(ToolError, match="Unknown weather station"):
        await mcp_client.call_tool("get_latest_weather", {"station": "00000"})
