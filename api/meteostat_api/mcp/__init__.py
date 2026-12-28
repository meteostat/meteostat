"""
MCP server

FastMCP tools on top of the core, served at ``/mcp``. Doesn't import the
Meteostat Python library.
"""

from meteostat_api.mcp.server import register, server_options

__all__ = ["register", "server_options"]
