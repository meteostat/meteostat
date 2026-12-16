"""
HTTP routes: weather stations
"""

from typing import Annotated

from fastapi import APIRouter, Query
from fastapi.responses import Response

from meteostat_api.core import stations
from meteostat_api.core.models import (
    InventoryResponse,
    StationListResponse,
    StationResponse,
)
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES, NOT_FOUND_RESPONSE
from meteostat_api.http.params import FieldsQuery, StationPath
from meteostat_api.http.responses import respond

router = APIRouter(tags=["Weather stations"], responses=ERROR_RESPONSES)


@router.get("/stations", response_model=StationListResponse)
def find_stations(
    context: ContextDep,
    q: Annotated[
        str | None,
        Query(
            description="Search term, matched against station names in all "
            "languages (case and accent insensitive), WMO and ICAO IDs; can't be "
            "combined with `wmo`, `icao` or `lat`/`lon`",
            examples=["frankfurt"],
        ),
    ] = None,
    country: Annotated[
        str | None,
        Query(description="ISO 3166-1 alpha-2 country code", examples=["DE"]),
    ] = None,
    region: Annotated[
        str | None,
        Query(
            description="Region code: ISO 3166-2 code (e.g. `DE-HE`) or its "
            "subdivision part (e.g. `HE`)",
            examples=["DE-HE"],
        ),
    ] = None,
    wmo: Annotated[
        str | None,
        Query(
            description="WMO station ID; can't be combined with `q`, `icao` or "
            "`lat`/`lon`",
            examples=["10637"],
        ),
    ] = None,
    icao: Annotated[
        str | None,
        Query(
            description="ICAO airport code; can't be combined with `q`, `wmo` or "
            "`lat`/`lon`",
            examples=["EDDF"],
        ),
    ] = None,
    lat: Annotated[
        float | None,
        Query(
            description="Latitude, to find nearby stations; requires `lon` and can't "
            "be combined with `q`, `wmo` or `icao`",
            examples=[50.11],
        ),
    ] = None,
    lon: Annotated[
        float | None,
        Query(
            description="Longitude, to find nearby stations; requires `lat`",
            examples=[8.68],
        ),
    ] = None,
    radius: Annotated[
        int | None,
        Query(
            description="Search radius in meters; requires `lat` and `lon`",
            examples=[50000],
        ),
    ] = None,
    limit: Annotated[
        int | None,
        Query(description="Number of results; default 10, maximum 100"),
    ] = None,
    offset: Annotated[
        int | None, Query(description="Number of results to skip; default 0")
    ] = None,
    fields: FieldsQuery = None,
) -> Response:
    """
    List and search weather stations

    Search by either `q`, `wmo`, `icao` or `lat`/`lon`; combining them
    returns an error. `country` and `region` can be added to any search, or
    used on their own. With `lat`/`lon`, results are sorted by distance and
    include `distance` in meters, otherwise they're sorted by `id`.
    `meta.total` is the total number of matches.
    """
    return respond(
        stations.find_stations(
            context,
            q=q,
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
        ),
    )


@router.get(
    "/stations/{station}",
    response_model=StationResponse,
    responses=NOT_FOUND_RESPONSE,
)
def get_station(
    context: ContextDep,
    station: StationPath,
    fields: FieldsQuery = None,
) -> Response:
    """
    Get a weather station

    `name` is the English name, `names` the names in other languages.
    """
    return respond(stations.get_station(context, station, fields))


@router.get(
    "/stations/{station}/inventory",
    response_model=InventoryResponse,
    responses=NOT_FOUND_RESPONSE,
)
def get_inventory(context: ContextDep, station: StationPath) -> Response:
    """
    Get a weather station's inventory

    Data availability per provider and parameter, sorted by `provider` and
    `parameter`. Includes Meteostat's datasets (`hourly`, `daily`,
    `monthly`) and the individual providers (e.g. `dwd_hourly`, `metar`).
    `start` and `end` are dates, `completeness` is a percentage (0-100).
    """
    return respond(stations.get_inventory(context, station))
