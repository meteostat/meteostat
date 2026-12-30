from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastmcp import Client

from meteostat_api.core.context import Context
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.mcp.dependencies import context_dependency


async def test_same_sources_for_http_and_mcp(app: FastAPI):
    seen = {}

    @app.get("/test/sources")
    def http_route(context: ContextDep):
        seen["http"] = context
        return {}

    mcp_context = context_dependency(app.state.context)

    @app.state.mcp.tool
    def mcp_tool(context: Context = mcp_context) -> str:
        """Test tool"""
        seen["mcp"] = context
        return "ok"

    with TestClient(app) as client:
        client.get("/test/sources")
    async with Client(app.state.mcp) as client:
        tools = await client.list_tools()
        await client.call_tool("mcp_tool", {})

    assert seen["http"] is seen["mcp"] is app.state.context
    tool = next(t for t in tools if t.name == "mcp_tool")
    assert "context" not in tool.input_schema.get("properties", {})
