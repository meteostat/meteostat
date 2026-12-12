"""
MCP server factory
"""

from fastmcp import FastMCP

from meteostat_api.version import VERSION

INSTRUCTIONS = """\
Historical weather and climate data from Meteostat: weather stations,
hourly, daily and monthly time series, climate normals and the latest
observations, for weather stations and for any location (computed from
nearby weather stations).
"""


def create_mcp() -> FastMCP:
    """
    Create the Meteostat MCP server
    """
    return FastMCP(
        "Meteostat",
        instructions=INSTRUCTIONS,
        version=VERSION,
        mask_error_details=True,
    )
