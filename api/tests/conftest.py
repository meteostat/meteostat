import time
from collections.abc import AsyncIterator, Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastmcp import Client
from meteostat.core.network import NetworkService

from meteostat_api import create_app
from meteostat_api.config import Settings
from meteostat_api.sources import Sources
from tests.fakes import FakeObservationSource, FakeTimeSeriesSource, station_source


@pytest.fixture(autouse=True)
def no_network(request, monkeypatch):
    """
    Unit tests never access the network
    """
    if request.node.get_closest_marker("integration"):
        return

    def blocked(*args, **kwargs):
        raise RuntimeError("Unit tests must not access the network")

    for method in ("get", "get_from_mirrors", "get_parquet"):
        monkeypatch.setattr(NetworkService, method, blocked)


@pytest.fixture
def settings() -> Settings:
    return Settings()


@pytest.fixture
def sources() -> Sources:
    """
    Offline data sources
    """
    return Sources(
        stations=station_source(),
        timeseries=FakeTimeSeriesSource(),
        observations=FakeObservationSource(),
    )


@pytest.fixture
def app(sources: Sources, settings: Settings) -> FastAPI:
    return create_app(sources=sources, settings=settings)


def wait_until_ready(client: TestClient, timeout: float = 5) -> None:
    deadline = time.monotonic() + timeout
    while client.get("/health").status_code != 200:
        if time.monotonic() > deadline:
            raise TimeoutError("The app didn't get ready")
        time.sleep(0.01)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as client:
        wait_until_ready(client)
        yield client


@pytest.fixture
async def mcp_client(app: FastAPI) -> AsyncIterator[Client]:
    """
    In-memory client of the app's MCP server
    """
    async with Client(app.state.mcp) as client:
        yield client
