"""
MCP tools: latest observations
"""

from inspect import cleandoc

from fastmcp import FastMCP
from fastmcp.tools.base import ToolResult

from meteostat_api.core import latest
from meteostat_api.core.context import Context
from meteostat_api.core.models import LatestResponse
from meteostat_api.mcp.dependencies import context_dependency
from meteostat_api.mcp.errors import map_errors
from meteostat_api.mcp.params import Parameters, Sources, StationId, Units
from meteostat_api.mcp.params import Timezone as TimezoneArg
from meteostat_api.mcp.results import READ_ONLY, output_schema, result


def register(mcp: FastMCP, context: Context) -> None:
    """
    Register the latest observations tool
    """
    ContextDep = context_dependency(context)
    hours = context.settings.latest_max_age / 3600

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(LatestResponse),
        description=cleandoc(f"""
        Get the current weather: the latest observations of a weather
        station, i.e. the newest value of each parameter from the last
        {hours:g} hours. `data.time` is the newest hour used; parameters
        without a recent value are left out, and `data` is null if there are
        no recent observations. Values are raw observations (not validated).
        For historical data, use get_weather.
        """),
    )
    @map_errors
    def get_latest_weather(
        station: StationId,
        parameters: Parameters = None,
        units: Units = "metric",
        timezone: TimezoneArg = None,
        sources: Sources = False,
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        return result(
            latest.station_latest(
                context, station, parameters, units, timezone, sources
            )
        )
