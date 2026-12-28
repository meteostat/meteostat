from fastapi import FastAPI
from fastapi.testclient import TestClient
from fastmcp import Client

from meteostat_api.dependencies import ContextDep


async def test_same_sources_for_http_and_mcp(app: FastAPI):
    seen = {}

    @app.get("/test/sources")
    def http_route(context: ContextDep):
        seen["http"] = context
        return {}

    @app.state.mcp.tool
    def mcp_tool(context: ContextDep) -> str:
        """Test tool"""
        seen["mcp"] = context
        return "ok"

    with TestClient(app) as client:
        client.get("/test/sources")
        # Through the MCP endpoint of the app (app.mcp())
        response = client.post(
            "/mcp",
            json={
                "jsonrpc": "2.0",
                "id": 1,
                "method": "tools/call",
                "params": {"name": "mcp_tool", "arguments": {}},
            },
            headers={"Accept": "application/json, text/event-stream"},
        )
        assert response.status_code == 200
        assert seen.pop("mcp") is app.state.context
    async with Client(app.state.mcp) as client:
        tools = await client.list_tools()
        await client.call_tool("mcp_tool", {})

    assert seen["http"] is seen["mcp"] is app.state.context
    tool = next(t for t in tools if t.name == "mcp_tool")
    assert "context" not in tool.input_schema.get("properties", {})
