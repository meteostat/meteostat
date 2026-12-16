"""
MCP tools: weather stations
"""

from typing import Annotated

from fastmcp import FastMCP
from fastmcp.tools.base import ToolResult
from pydantic import Field

from meteostat_api.core import stations
from meteostat_api.core.context import Context
from meteostat_api.core.models import (
    StationListResponse,
    StationWithInventoryResponse,
)
from meteostat_api.mcp.dependencies import context_dependency
from meteostat_api.mcp.errors import map_errors
from meteostat_api.mcp.params import Fields, StationFields, StationId
from meteostat_api.mcp.results import READ_ONLY, output_schema, result


def register(mcp: FastMCP, context: Context) -> None:
    """
    Register the weather station tools
    """
    ContextDep = context_dependency(context)

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(StationListResponse),
    )
    @map_errors
    def find_stations(
        query: Annotated[
            str | None,
            Field(
                description="Search term, matched against station names in all "
                "languages (case and accent insensitive), WMO and ICAO IDs, "
                "e.g. 'frankfurt' or 'EDDF'. Not together with lat/lon, wmo or "
                "icao."
            ),
        ] = None,
        country: Annotated[
            str | None,
            Field(description="ISO 3166-1 alpha-2 country code, e.g. 'DE'"),
        ] = None,
        region: Annotated[
            str | None,
            Field(
                description="Region: ISO 3166-2 code, e.g. 'DE-HE' or 'US-NY', or "
                "the subdivision part returned in a station's `region` (e.g. "
                "'HE'), ideally together with country"
            ),
        ] = None,
        wmo: Annotated[
            str | None,
            Field(description="WMO station ID. Not together with other searches."),
        ] = None,
        icao: Annotated[
            str | None,
            Field(description="ICAO airport code. Not together with other searches."),
        ] = None,
        lat: Annotated[
            float | None,
            Field(
                description="Latitude, to find nearby stations; requires lon. Not "
                "together with query, wmo or icao."
            ),
        ] = None,
        lon: Annotated[
            float | None,
            Field(description="Longitude, to find nearby stations; requires lat"),
        ] = None,
        radius: Annotated[
            int | None,
            Field(
                description="Maximum distance in meters (optional); requires lat "
                "and lon"
            ),
        ] = None,
        limit: Annotated[
            int, Field(description="Number of results (1-100)")
        ] = stations.DEFAULT_LIMIT,
        offset: Annotated[int, Field(description="Number of results to skip")] = 0,
        fields: StationFields = None,
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        """
        Find weather stations, in one of these ways:
        - Near a location: pass only lat and lon, and optionally limit and
          offset. Don't add the name of the place as query. Results are
          sorted by distance (meters, in `distance`).
        - By name: pass query, optionally with country and region.
        - By ID: pass either wmo or icao.
        - By area: pass country and/or region.

        query, wmo, icao and lat/lon can't be combined. Without lat/lon,
        results are sorted by ID. `meta.total` is the number of matches. Use
        the station `id` with the other tools. For weather data at a
        location, pass lat/lon directly to the other tools instead of
        looking up stations first.
        """
        return result(
            stations.find_stations(
                context,
                q=query,
                country=country,
                region=region,
                wmo=wmo,
                icao=icao,
                lat=lat,
                lon=lon,
                radius=radius,
                limit=limit,
                offset=offset,
                fields=fields,
            )
        )

    @mcp.tool(
        annotations=READ_ONLY,
        output_schema=output_schema(StationWithInventoryResponse),
    )
    @map_errors
    def get_station(
        station: StationId,
        include_inventory: Annotated[
            bool,
            Field(
                description="Include the inventory: first and last date and "
                "completeness (percent) of the data per provider and parameter. "
                "Providers 'hourly', 'daily' and 'monthly' are Meteostat's merged "
                "datasets (what get_weather returns without model data); the "
                "others are the individual sources. Updated daily, so recent "
                "real-time observations and forecasts aren't included."
            ),
        ] = False,
        fields: Fields = None,
        context: Context = ContextDep,  # type: ignore[assignment]
    ) -> ToolResult:
        """
        Get a weather station's meta data (name, country, region,
        coordinates, elevation, time zone, identifiers such as WMO and ICAO),
        optionally with its inventory, which tells which data is available
        for which period.
        """
        return result(
            stations.get_station_with_inventory(
                context, station, fields, inventory=include_inventory
            )
        )
