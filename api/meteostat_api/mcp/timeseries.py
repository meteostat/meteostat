"""
MCP tools: weather data and climate normals
"""

from inspect import cleandoc
from typing import Annotated

from fastmcp import FastMCP
from fastmcp.tools.base import ToolResult
from pydantic import Field

from meteostat_api.core import points, timeseries
from meteostat_api.core.catalog import DEFAULT_NORMALS_PERIOD, Granularity
from meteostat_api.core.context import Context
from meteostat_api.core.models import NormalsResult, TimeSeriesResult
from meteostat_api.mcp.dependencies import context_dependency
from meteostat_api.mcp.errors import map_errors
from meteostat_api.mcp.params import (
    Anomalies,
    Elevation,
    HourlyTimezone,
    Lat,
    Lon,
    Model,
    OptionalStationId,
    Sources,
    Trends,
    Units,
    parameters,
)
from meteostat_api.mcp.results import READ_ONLY, output_schema, result

WeatherParameters = parameters(
    Granularity.HOURLY, Granularity.DAILY, Granularity.MONTHLY, Granularity.ANNUAL
)
NormalsParameters = parameters(Granularity.NORMALS)


def register(mcp: FastMCP, context: Context) -> None:
    """
    Register the weather data tools
    """
    ContextDep = context_dependency(context)
    settings = context.settings
    normals_start, normals_end = DEFAULT_NORMALS_PERIOD

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(TimeSeriesResult),
        description=cleandoc(f"""
        Get historical weather data (hourly, daily, monthly or annual) for a
        weather station, or for any location (lat/lon, optionally elevation),
        which is computed from nearby weather stations.

        Date formats and limits by granularity (end is inclusive):
        - hourly: start/end as ISO 8601 date or datetime (e.g. '2024-07-01'
          or '2024-07-01T06:00'), required, at most {settings.hourly_max_days}
          days. Times are returned with their UTC offset in `timezone`.
        - daily: start/end as YYYY-MM-DD, required, at most
          {settings.daily_max_days} days.
        - monthly: start/end as YYYY-MM, optional.
        - annual: start/end as YYYY, optional. Complete years only, so use
          monthly data for the current year. For long-term trends, use
          trends=true and a single station with a long record, not lat/lon:
          the stations which a location is computed from change over the
          years, which looks like warming or cooling.

        Returns `meta` (units, attribution, licenses) and `data`: one row per
        hour/day/month/year with data (periods without any data are left out;
        missing values within a row are null). For locations, `meta` also has
        the rounded `location` and the `stations` used.

        With model=true (default), gaps are filled with model data, which
        also covers recent and future days with forecasts. Use model=false
        for observations only, and sources=true to see the provider of each
        value. For the current weather, request today's hourly data. Find
        station IDs with find_stations.
        """),
    )
    @map_errors
    def get_weather(
        granularity: Annotated[
            str,
            Field(
                description="hourly, daily, monthly or annual",
                json_schema_extra={"enum": [str(g) for g in timeseries.SERIES]},
            ),
        ],
        station: OptionalStationId = None,
        lat: Lat = None,
        lon: Lon = None,
        elevation: Elevation = None,
        start: Annotated[
            str | int | None, Field(description="Start of the period (see formats)")
        ] = None,
        end: Annotated[
            str | int | None, Field(description="End of the period, inclusive")
        ] = None,
        parameters: WeatherParameters = None,  # type: ignore[valid-type]
        units: Units = "metric",
        timezone: HourlyTimezone = None,
        model: Model = True,
        sources: Sources = False,
        anomalies: Anomalies = False,
        trends: Trends = False,
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        # Years are often sent as numbers
        start = None if start is None else str(start)
        end = None if end is None else str(end)
        if points.is_point(station, lat, lon, elevation):
            return result(
                points.point_timeseries(
                    context,
                    lat,
                    lon,
                    elevation,
                    granularity,
                    start,
                    end,
                    parameters,
                    units,
                    model,
                    timezone,
                    sources,
                    anomalies,
                    trends,
                )
            )
        return result(
            timeseries.station_timeseries(
                context,
                station or "",
                granularity,
                start,
                end,
                parameters,
                units,
                model,
                timezone,
                sources,
                anomalies,
                trends,
            )
        )

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(NormalsResult),
        description=cleandoc(f"""
        Get climate normals (long-term monthly averages) for a weather
        station or any location (lat/lon, optionally elevation; computed
        from nearby weather stations): one row per month (`time` 1-12).
        Without start/end, the latest reference period with enough data is
        used: {normals_start}-{normals_end} or an earlier one. Custom periods are given as
        years and must span at least {settings.normals_min_years} years,
        otherwise no data is returned. `meta.period` is the period
        used, `meta.completeness` the share of available monthly values in
        percent, `meta.climate` the Köppen-Geiger climate class.
        """),
    )
    @map_errors
    def get_climate_normals(
        station: OptionalStationId = None,
        lat: Lat = None,
        lon: Lon = None,
        elevation: Elevation = None,
        start: Annotated[
            int | None, Field(description="Start year, e.g. 1961 (with end)")
        ] = None,
        end: Annotated[
            int | None, Field(description="End year, inclusive, e.g. 1990")
        ] = None,
        parameters: NormalsParameters = None,  # type: ignore[valid-type]
        units: Units = "metric",
        model: Model = True,
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        if points.is_point(station, lat, lon, elevation):
            return result(
                points.point_normals(
                    context,
                    lat,
                    lon,
                    elevation,
                    start,
                    end,
                    parameters,
                    units,
                    model,
                )
            )
        return result(
            timeseries.station_normals(
                context, station or "", start, end, parameters, units, model
            )
        )
