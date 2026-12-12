"""
Core context

The data sources and settings of an app. The HTTP API and the MCP server get
the same context object (as FastAPI and FastMCP dependencies), so a replaced
data source applies to both.
"""

from dataclasses import dataclass

from meteostat_api.config import Settings
from meteostat_api.sources import Sources


@dataclass(frozen=True)
class Context:
    """
    The data sources and settings used by the core
    """

    sources: Sources
    settings: Settings
