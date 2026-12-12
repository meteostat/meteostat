"""
Integration tests against the live Meteostat data

Run with ``poetry run pytest -m integration``. They use the default data
sources (the Meteostat Python library) and need network access.
"""

from collections.abc import Iterator

import pytest
from fastapi.testclient import TestClient
from fastmcp import Client

from meteostat_api import create_app
from meteostat_api.config import Settings
from tests.conftest import wait_until_ready

pytestmark = pytest.mark.integration

# Frankfurt Airport: long records from DWD
STATION = "10637"
FRANKFURT = "lat=50.11&lon=8.68"


@pytest.fixture(scope="module")
def app():
    return create_app(settings=Settings())


@pytest.fixture(scope="module")
def client(app) -> Iterator[TestClient]:
    with TestClient(app) as client:
        wait_until_ready(client, timeout=120)
        yield client


def _ok(client: TestClient, url: str) -> dict:
    response = client.get(url)
    assert response.status_code == 200, response.text
    return response.json()


def test_parameters_and_providers(client):
    assert {p["id"] for p in _ok(client, "/parameters")["data"]} >= {"temp", "prcp"}
    assert any(p["id"] == "dwd_hourly" for p in _ok(client, "/providers")["data"])


def test_stations(client):
    body = _ok(client, "/stations?icao=EDDF")

    assert body["meta"]["total"] == 1
    assert body["data"][0]["id"] == STATION
    assert _ok(client, "/stations?country=DE&limit=100")["meta"]["total"] > 500
    assert (
        _ok(client, f"/stations?{FRANKFURT}&radius=20000")["data"][0]["distance"]
        < 20000
    )


def test_station(client):
    body = _ok(client, f"/stations/{STATION}?fields=id,name,names")

    assert body["data"]["name"] == "Frankfurt Airport"
    assert body["data"]["names"]["de"] == "Frankfurt Flughafen"


def test_inventory(client):
    data = _ok(client, f"/stations/{STATION}/inventory")["data"]
    providers = {row["provider"] for row in data}

    assert {"hourly", "daily", "monthly", "dwd_hourly"} <= providers


def test_hourly(client):
    body = _ok(
        client,
        f"/stations/{STATION}/hourly?start=2024-07-01&end=2024-07-02"
        "&timezone=Europe/Berlin&sources=true",
    )

    assert len(body["data"]) == 48
    assert body["data"][0]["time"] == "2024-07-01T00:00:00+02:00"
    assert all(row["temp"] is not None for row in body["data"])
    assert "Deutscher Wetterdienst" in body["meta"]["attribution"]
    assert body["data"][0]["sources"]["temp"]


def test_daily_imperial(client):
    body = _ok(
        client,
        f"/stations/{STATION}/daily?start=2024-01-01&end=2024-12-31&units=imperial",
    )

    assert len(body["data"]) == 366
    assert body["meta"]["units"]["temp"] == "°F"


def test_monthly(client):
    body = _ok(client, f"/stations/{STATION}/monthly?start=2000-01&end=2000-12")

    assert [row["time"] for row in body["data"]][:2] == ["2000-01", "2000-02"]


def test_normals(client):
    body = _ok(client, f"/stations/{STATION}/normals")

    assert body["meta"]["period"] == {"start": 1991, "end": 2020}
    assert body["meta"]["completeness"] > 90
    assert len(body["data"]) == 12
    assert 15 < body["data"][6]["temp"] < 25


def test_point(client):
    body = _ok(
        client,
        f"/point/daily?{FRANKFURT}&elevation=112&start=2024-07-01&end=2024-07-31",
    )

    assert len(body["data"]) == 31
    assert body["meta"]["stations"]
    assert all(row["temp"] is not None for row in body["data"])
    assert len(_ok(client, f"/point/normals?{FRANKFURT}")["data"]) == 12


def test_csv(client):
    response = client.get(
        f"/stations/{STATION}/daily?start=2024-01-01&end=2024-01-03&parameters=temp",
        headers={"Accept": "text/csv"},
    )

    assert response.text.splitlines()[0] == "time,temp"
    assert len(response.text.splitlines()) == 4


async def test_mcp(client, app):
    async with Client(app.state.mcp) as mcp:
        stations = await mcp.call_tool("find_stations", {"query": "Frankfurt"})
        weather = await mcp.call_tool(
            "get_weather",
            {
                "lat": 50.11,
                "lon": 8.68,
                "granularity": "monthly",
                "start": "2023-01",
                "end": "2023-12",
            },
        )

    assert stations.structured_content["meta"]["total"] > 0
    assert len(weather.structured_content["data"]) == 12


def test_mcp_over_http(client):
    response = client.post(
        "/mcp",
        json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
        headers={"Accept": "application/json, text/event-stream"},
    )

    assert response.status_code == 200
    assert "get_weather" in response.text
