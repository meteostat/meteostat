"""
MCP server factory
"""

from fastmcp import FastMCP

from meteostat_api.core.context import Context
from meteostat_api.mcp import latest, meta, stations, timeseries
from meteostat_api.version import VERSION

INSTRUCTIONS = """\
Historical weather and climate data from Meteostat: weather stations,
hourly, daily and monthly time series, climate normals and the latest
observations, for weather stations and for any location (computed from
nearby weather stations).
"""


def create_mcp(context: Context) -> FastMCP:
    """
    Create the Meteostat MCP server

    Tools get the data sources and settings from ``context``, the same
    object the HTTP API uses.
    """
    mcp = FastMCP(
        "Meteostat",
        instructions=INSTRUCTIONS,
        version=VERSION,
        mask_error_details=True,
    )
    meta.register(mcp, context)
    stations.register(mcp, context)
    timeseries.register(mcp, context)
    latest.register(mcp, context)
    return mcp
