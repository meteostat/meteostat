"""
MCP server

FastMCP tools on top of the core, served at ``/mcp``. Doesn't import the
Meteostat Python library.
"""

from meteostat_api.mcp.server import create_mcp

__all__ = ["create_mcp"]
