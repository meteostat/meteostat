from collections.abc import AsyncIterator, Iterator

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastmcp import Client

from meteostat_api import create_app
from meteostat_api.config import Settings


@pytest.fixture
def settings() -> Settings:
    return Settings()


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings=settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app, raise_server_exceptions=False) as client:
        yield client


@pytest.fixture
async def mcp_client(app: FastAPI) -> AsyncIterator[Client]:
    """
    In-memory client of the app's MCP server
    """
    async with Client(app.state.mcp) as client:
        yield client
