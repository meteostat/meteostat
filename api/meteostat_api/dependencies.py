"""
Dependencies shared by the HTTP API and the MCP server

Routes and tools declare the same parameter, ``context: ContextDep``:
FastAPI resolves its ``Depends()``, FastMCP its own, and both provide the
same ``Context`` object, so a replaced data source applies to both. FastMCP
hides the parameter from the tool's input schema.
"""

from typing import Annotated

from fastapi import Depends, Request
from fastmcp.dependencies import CurrentContext
from fastmcp.dependencies import Depends as MCPDepends
from fastmcp.server.context import Context as MCPContext

from meteostat_api.core.context import Context

# Key of the core context in the MCP server's lifespan context
CONTEXT_KEY = "context"


def get_context(request: Request) -> Context:
    """
    The app's core context (data sources and settings), for HTTP routes
    """
    return request.app.state.context


def get_mcp_context(ctx: MCPContext = CurrentContext()) -> Context:
    """
    The app's core context, for MCP tools

    The MCP server's lifespan provides it (see ``meteostat_api.mcp.server``).
    """
    return ctx.lifespan_context[CONTEXT_KEY]


ContextDep = Annotated[Context, Depends(get_context), MCPDepends(get_mcp_context)]
