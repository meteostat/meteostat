"""
Extensions can add routes, middleware and MCP tools, and replace data
sources for both interfaces
"""

from dataclasses import replace

from fastapi import FastAPI, Request
from fastapi.testclient import TestClient
from fastmcp import Client

from meteostat_api import create_app
from meteostat_api.config import Settings
from meteostat_api.sources import Sources, StationRecord
from tests.conftest import wait_until_ready
from tests.fakes import FakeObservationSource, FakeTimeSeriesSource, station_source

MCP_HEADERS = {"Accept": "application/json, text/event-stream"}


class RenamingStationSource:
    """
    A replaced station source: wraps the default one and renames stations
    """

    def __init__(self) -> None:
        self.inner = station_source()
        self.nearby_calls = 0

    def _rename(self, record: StationRecord) -> StationRecord:
        return replace(record, name=f"Custom {record.name}")

    def get(self, station_id):
        record = self.inner.get(station_id)
        return self._rename(record) if record else None

    def search(self, query):
        page = self.inner.search(query)
        return replace(page, items=[self._rename(r) for r in page.items])

    def nearby(self, latitude, longitude, radius, limit=None):
        self.nearby_calls += 1
        return [
            self._rename(r) for r in self.inner.nearby(latitude, longitude, radius, 1)
        ]

    def inventory(self, station_id):
        return []


def _extended_app() -> tuple[FastAPI, RenamingStationSource]:
    stations = RenamingStationSource()
    app = create_app(
        sources=Sources(
            stations=stations,
            timeseries=FakeTimeSeriesSource(),
            observations=FakeObservationSource(),
        ),
        settings=Settings(),
    )

    @app.get("/internal/hello")
    def hello(request: Request) -> dict:
        return {"hello": request.app.state.context.sources.stations.get("10637").name}

    @app.middleware("http")
    async def add_header(request: Request, call_next):
        response = await call_next(request)
        response.headers["X-Extension"] = "yes"
        return response

    @app.state.mcp.tool
    def hello_tool(name: str) -> str:
        """Say hello"""
        return f"Hello {name}"

    return app, stations


def test_routes_and_middleware():
    app, _ = _extended_app()
    with TestClient(app) as client:
        wait_until_ready(client)
        response = client.get("/internal/hello")
        stations = client.get("/stations/10637")

    assert response.json() == {"hello": "Custom Frankfurt Airport"}
    assert response.headers["X-Extension"] == "yes"
    assert stations.headers["X-Extension"] == "yes"


async def test_mcp_tools():
    app, _ = _extended_app()
    async with Client(app.state.mcp) as client:
        result = await client.call_tool("hello_tool", {"name": "Meteostat"})

    assert result.data == "Hello Meteostat"


def test_mcp_tools_over_http():
    app, _ = _extended_app()
    with TestClient(app) as client:
        response = client.post(
            "/mcp",
            json={"jsonrpc": "2.0", "id": 1, "method": "tools/list", "params": {}},
            headers=MCP_HEADERS,
        )

    assert response.status_code == 200
    assert "hello_tool" in response.text
    assert "get_weather" in response.text


async def test_replaced_source_applies_to_http_and_mcp():
    app, stations = _extended_app()
    with TestClient(app) as client:
        wait_until_ready(client)
        http = client.get("/stations/10637").json()
        point = client.get(
            "/point/daily?lat=50.11&lon=8.68&start=2024-01-01&end=2024-01-01"
        ).json()
    async with Client(app.state.mcp) as client:
        mcp = await client.call_tool("get_station", {"station": "10637"})
        mcp_point = await client.call_tool(
            "get_weather",
            {
                "lat": 50.11,
                "lon": 8.68,
                "granularity": "daily",
                "start": "2024-01-01",
                "end": "2024-01-01",
            },
        )

    assert http["data"]["name"] == "Custom Frankfurt Airport"
    assert mcp.structured_content == http
    # Point data gets nearby stations through the replaced source
    assert point["meta"]["stations"] == [
        {"id": "D1424", "name": "Custom Frankfurt  Westend", "distance": 2025}
    ]
    assert mcp_point.structured_content["meta"]["stations"] == point["meta"]["stations"]
    assert stations.nearby_calls == 2


def test_default_sources_for_anything_not_given():
    app = create_app(sources=Sources(timeseries=FakeTimeSeriesSource()))

    assert isinstance(app.state.context.sources.timeseries, FakeTimeSeriesSource)
    assert type(app.state.context.sources.stations).__name__ == "LibraryStationSource"
