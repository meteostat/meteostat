import pytest
from fastapi import FastAPI, HTTPException
from fastapi.testclient import TestClient
from fastmcp import Client
from fastmcp.exceptions import ToolError

from meteostat_api.core.errors import NotFoundError, ValidationError
from meteostat_api.mcp.errors import map_errors


@pytest.fixture
def error_app(app: FastAPI) -> FastAPI:
    @app.get("/test/invalid")
    def invalid():
        raise ValidationError.param("units", "Invalid unit system 'x'")

    @app.get("/test/missing")
    def missing():
        raise NotFoundError("Unknown weather station 'x'")

    @app.get("/test/crash")
    def crash():
        raise RuntimeError("secret details")

    @app.get("/test/nonstandard")
    def nonstandard():
        raise HTTPException(status_code=499, detail="Client closed request")

    @app.get("/test/typed")
    def typed(limit: int = 10):
        return {"limit": limit}

    mcp = app.state.mcp

    @mcp.tool
    @map_errors
    def invalid_tool(value: str) -> str:
        """Raise a validation error"""
        raise ValidationError.param("value", f"Invalid value '{value}'")

    @mcp.tool
    @map_errors
    async def async_invalid_tool(value: str) -> str:
        """Raise a validation error in an async tool"""
        raise ValidationError.param("value", f"Invalid async value '{value}'")

    @mcp.tool
    @map_errors
    def crash_tool() -> str:
        """Fail unexpectedly"""
        raise RuntimeError("secret details")

    return app


@pytest.fixture
def error_client(error_app: FastAPI):
    with TestClient(error_app, raise_server_exceptions=False) as client:
        yield client


def test_validation_error(error_client):
    response = error_client.get("/test/invalid")

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Bad Request",
        "status": 400,
        "detail": "Invalid unit system 'x'",
        "invalid_params": [{"name": "units", "reason": "Invalid unit system 'x'"}],
    }


def test_nonstandard_status(error_client):
    response = error_client.get("/test/nonstandard")

    assert response.status_code == 499
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Error",
        "status": 499,
        "detail": "Client closed request",
    }


def test_request_validation_error(error_client):
    response = error_client.get("/test/typed?limit=abc")
    body = response.json()

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert body["invalid_params"][0]["name"] == "limit"
    assert body["detail"].startswith("Invalid value for 'limit'")


def test_not_found(error_client):
    response = error_client.get("/test/missing")

    assert response.status_code == 404
    assert response.json()["detail"] == "Unknown weather station 'x'"


def test_unknown_route(error_client):
    response = error_client.get("/unknown")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json() == {
        "type": "about:blank",
        "title": "Not Found",
        "status": 404,
    }


def test_internal_error_hides_details(error_client, caplog):
    response = error_client.get("/test/crash")

    assert response.status_code == 500
    assert response.headers["content-type"] == "application/problem+json"
    assert "secret" not in response.text
    assert "secret details" in caplog.text


async def test_mcp_validation_error(error_app):
    async with Client(error_app.state.mcp) as client:
        with pytest.raises(ToolError, match="Invalid value 'x'"):
            await client.call_tool("invalid_tool", {"value": "x"})


async def test_mcp_async_validation_error(error_app):
    async with Client(error_app.state.mcp) as client:
        with pytest.raises(ToolError, match="Invalid async value 'x'"):
            await client.call_tool("async_invalid_tool", {"value": "x"})


async def test_mcp_unexpected_error_is_masked(error_app):
    async with Client(error_app.state.mcp) as client:
        with pytest.raises(ToolError) as info:
            await client.call_tool("crash_tool", {})

    assert "secret" not in str(info.value)
