"""
MCP tools: weather data and climate normals
"""

from inspect import cleandoc
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.tools.base import ToolResult
from pydantic import Field

from meteostat_api.core import timeseries
from meteostat_api.core.catalog import DEFAULT_NORMALS_PERIOD
from meteostat_api.core.context import Context
from meteostat_api.core.models import NormalsResponse, TimeSeriesResponse
from meteostat_api.mcp.dependencies import context_dependency
from meteostat_api.mcp.errors import map_errors
from meteostat_api.mcp.params import (
    Model,
    Parameters,
    Sources,
    StationId,
    Timezone,
    Units,
)
from meteostat_api.mcp.results import READ_ONLY, output_schema, result


def register(mcp: FastMCP, context: Context) -> None:
    """
    Register the weather data tools
    """
    ContextDep = context_dependency(context)
    settings = context.settings
    normals_start, normals_end = DEFAULT_NORMALS_PERIOD

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(TimeSeriesResponse),
        description=cleandoc(f"""
        Get historical weather data (hourly, daily or monthly) for a weather
        station.

        Date formats and limits by granularity (end is inclusive):
        - hourly: start/end as ISO 8601 date or datetime (e.g. '2024-07-01'
          or '2024-07-01T06:00'), required, at most {settings.hourly_max_days}
          days. Times are returned with their UTC offset in `timezone`.
        - daily: start/end as YYYY-MM-DD, required, at most
          {settings.daily_max_days} days.
        - monthly: start/end as YYYY-MM, optional.

        Returns `meta` (units, attribution, licenses) and `data` (one row per
        hour/day/month; missing values are null). Find station IDs with
        find_stations.
        """),
    )
    @map_errors
    def get_weather(
        station: StationId,
        granularity: Annotated[
            str,
            Field(
                description="hourly, daily or monthly",
                json_schema_extra={"enum": ["hourly", "daily", "monthly"]},
            ),
        ],
        start: Annotated[
            str | None, Field(description="Start of the period (see formats)")
        ] = None,
        end: Annotated[
            str | None, Field(description="End of the period, inclusive")
        ] = None,
        parameters: Parameters = None,
        units: Units = "metric",
        timezone: Timezone = None,
        model: Model = True,
        sources: Sources = False,
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        return result(
            timeseries.station_timeseries(
                context,
                station,
                granularity,
                start,
                end,
                parameters,
                units,
                model,
                timezone,
                sources,
            )
        )

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(NormalsResponse),
        description=cleandoc(f"""
        Get climate normals (long-term monthly averages) for a weather
        station: one row per month (`time` 1-12). Without start/end, the
        standard reference period {normals_start}-{normals_end} is used.
        Custom periods are given as years and must span at least
        {settings.normals_min_years} years, otherwise no data is returned. `meta.period` is the period
        used, `meta.completeness` the share of available monthly values in
        percent.
        """),
    )
    @map_errors
    def get_climate_normals(
        station: StationId,
        start: Annotated[
            int | None, Field(description="Start year, e.g. 1961 (with end)")
        ] = None,
        end: Annotated[
            int | None, Field(description="End year, inclusive, e.g. 1990")
        ] = None,
        parameters: Parameters = None,
        units: Units = "metric",
        model: Model = True,
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        return result(
            timeseries.station_normals(
                context, station, start, end, parameters, units, model
            )
        )
