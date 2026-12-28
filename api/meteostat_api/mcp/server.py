"""
MCP server

The app creates the server with ``app.mcp(**server_options(context))`` and
adds the tools with ``register(mcp, settings)``.
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Any

from fastmcp import FastMCP

from meteostat_api.config import Settings
from meteostat_api.core.context import Context
from meteostat_api.dependencies import CONTEXT_KEY
from meteostat_api.mcp import meta, stations, timeseries
from meteostat_api.version import VERSION

INSTRUCTIONS = """\
Historical weather and climate data from Meteostat: weather stations,
hourly, daily and monthly time series and climate normals, for weather
stations and for any location (computed from nearby weather stations).
"""


def server_options(context: Context) -> dict[str, Any]:
    """
    Arguments of the Meteostat MCP server (``FastMCP()``)

    Its lifespan provides ``context``, the same object the HTTP API uses, to
    the tools (see ``meteostat_api.dependencies``).
    """

    @asynccontextmanager
    async def lifespan(_: FastMCP) -> AsyncIterator[dict[str, Any]]:
        yield {CONTEXT_KEY: context}

    return {
        "name": "Meteostat",
        "instructions": INSTRUCTIONS,
        "version": VERSION,
        "mask_error_details": True,
        "lifespan": lifespan,
    }


def register(mcp: FastMCP, settings: Settings) -> None:
    """
    Register the Meteostat tools
    """
    meta.register(mcp)
    stations.register(mcp)
    timeseries.register(mcp, settings)
