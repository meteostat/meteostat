import meteostat as ms
import pytest
from fastapi.testclient import TestClient

from meteostat_api import __version__, create_app
from meteostat_api.config import Settings

MCP_HEADERS = {"Accept": "application/json, text/event-stream"}
INITIALIZE = {
    "jsonrpc": "2.0",
    "id": 1,
    "method": "initialize",
    "params": {
        "protocolVersion": "2025-06-18",
        "capabilities": {},
        "clientInfo": {"name": "test", "version": "1"},
    },
}


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_user_agent(app, monkeypatch):
    assert ms.config.user_agent == f"meteostat-api/{__version__}"


def test_user_agent_from_env(monkeypatch):
    monkeypatch.setenv("MS_USER_AGENT", "custom/1.0")
    monkeypatch.setattr(ms.config, "user_agent", "custom/1.0")
    create_app(settings=Settings())

    assert ms.config.user_agent == "custom/1.0"


def test_mcp_mounted(client):
    for path in ("/mcp", "/mcp/"):
        response = client.post(path, json=INITIALIZE, headers=MCP_HEADERS)

        assert response.status_code == 200
        assert "Meteostat" in response.text


@pytest.mark.parametrize(
    "headers",
    [{"Host": "api.example.com"}, {"Origin": "https://example.com"}],
)
def test_mcp_any_host_and_origin(client, headers):
    response = client.post("/mcp", json=INITIALIZE, headers={**MCP_HEADERS, **headers})

    assert response.status_code == 200


@pytest.mark.parametrize(
    ("method", "path", "status"), [("GET", "/mcp", 405), ("POST", "/mcp/foo", 404)]
)
def test_mcp_errors_are_problems(client, method, path, status):
    response = client.request(method, path, headers=MCP_HEADERS)

    assert response.status_code == status
    assert response.headers["content-type"] == "application/problem+json"


def test_mcp_disabled(sources):
    app = create_app(sources=sources, settings=Settings(mcp=False))

    assert app.state.mcp is None
    with TestClient(app) as client:
        response = client.post("/mcp", json=INITIALIZE, headers=MCP_HEADERS)

    assert response.status_code == 404


async def test_mcp_client(mcp_client):
    tools = {tool.name for tool in await mcp_client.list_tools()}

    assert {"list_parameters", "list_providers"} <= tools
