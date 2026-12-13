"""
HTTP routes: weather station time series
"""

from typing import Annotated

from fastapi import APIRouter, Query, Request
from fastapi.responses import Response

from meteostat_api.core import timeseries
from meteostat_api.core.catalog import DEFAULT_NORMALS_PERIOD, Granularity
from meteostat_api.core.models import NormalsResponse, TimeSeriesResponse
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES, NOT_FOUND_RESPONSE
from meteostat_api.http.params import (
    ModelQuery,
    ParametersQuery,
    SourcesQuery,
    StationPath,
    TimezoneQuery,
    UnitsQuery,
)
from meteostat_api.http.responses import CSV_RESPONSE, respond

# Hourly only, but accepted (and rejected) by the other granularities, so
# that HTTP and MCP report the same error
HiddenTimezoneQuery = Annotated[str | None, Query(include_in_schema=False)]

router = APIRouter(
    tags=["Weather stations"],
    responses={**ERROR_RESPONSES, **NOT_FOUND_RESPONSE},
)


@router.get(
    "/stations/{station}/hourly",
    response_model=TimeSeriesResponse,
    responses=CSV_RESPONSE,
)
def station_hourly(
    request: Request,
    context: ContextDep,
    station: StationPath,
    start: Annotated[
        str | None,
        Query(
            description="Start: ISO 8601 date or datetime, in `timezone` unless "
            "it has an offset (required)",
            examples=["2024-01-01"],
        ),
    ] = None,
    end: Annotated[
        str | None,
        Query(
            description="End (inclusive): ISO 8601 date or datetime (required); "
            "at most `MS_API_HOURLY_MAX_DAYS` (default 30) days after `start`",
            examples=["2024-01-07"],
        ),
    ] = None,
    timezone: TimezoneQuery = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
) -> Response:
    """
    Get a weather station's hourly data

    Times are returned as ISO 8601 datetimes with offset in `timezone`.
    Hourly data of the last three days is completed with real-time
    observations.
    """
    return respond(
        request,
        timeseries.station_timeseries(
            context,
            station,
            Granularity.HOURLY,
            start,
            end,
            parameters,
            units,
            model,
            timezone,
            sources,
        ),
        csv_allowed=True,
    )


@router.get(
    "/stations/{station}/daily",
    response_model=TimeSeriesResponse,
    responses=CSV_RESPONSE,
)
def station_daily(
    request: Request,
    context: ContextDep,
    station: StationPath,
    start: Annotated[
        str | None,
        Query(description="Start date: YYYY-MM-DD (required)", examples=["2024-01-01"]),
    ] = None,
    end: Annotated[
        str | None,
        Query(
            description="End date (inclusive): YYYY-MM-DD (required); at most "
            "`MS_API_DAILY_MAX_DAYS` (default 3660) days",
            examples=["2024-12-31"],
        ),
    ] = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get a weather station's daily data
    """
    return respond(
        request,
        timeseries.station_timeseries(
            context,
            station,
            Granularity.DAILY,
            start,
            end,
            parameters,
            units,
            model,
            timezone,
            sources,
        ),
        csv_allowed=True,
    )


@router.get(
    "/stations/{station}/monthly",
    response_model=TimeSeriesResponse,
    responses=CSV_RESPONSE,
)
def station_monthly(
    request: Request,
    context: ContextDep,
    station: StationPath,
    start: Annotated[
        str | None,
        Query(
            description="Start month: YYYY-MM (optional, default: first available)",
            examples=["2020-01"],
        ),
    ] = None,
    end: Annotated[
        str | None,
        Query(
            description="End month (inclusive): YYYY-MM (optional, default: last "
            "available)",
            examples=["2024-12"],
        ),
    ] = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get a weather station's monthly data
    """
    return respond(
        request,
        timeseries.station_timeseries(
            context,
            station,
            Granularity.MONTHLY,
            start,
            end,
            parameters,
            units,
            model,
            timezone,
            sources,
        ),
        csv_allowed=True,
    )


@router.get(
    "/stations/{station}/normals",
    response_model=NormalsResponse,
    responses=CSV_RESPONSE,
)
def station_normals(
    request: Request,
    context: ContextDep,
    station: StationPath,
    start: Annotated[
        int | None,
        Query(
            description="Start year (optional, together with `end`; default: the "
            "library's reference period, currently "
            f"{DEFAULT_NORMALS_PERIOD[0]}-{DEFAULT_NORMALS_PERIOD[1]})",
            examples=[1961],
        ),
    ] = None,
    end: Annotated[
        int | None,
        Query(description="End year (inclusive)", examples=[1990]),
    ] = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
) -> Response:
    """
    Get a weather station's climate normals

    One row per month (`time` 1-12). `meta.period` is the reference period
    used and `meta.completeness` the share of available monthly values in
    percent. Periods shorter than `MS_API_NORMALS_MIN_YEARS` (default 10)
    return no data.
    """
    return respond(
        request,
        timeseries.station_normals(
            context, station, start, end, parameters, units, model
        ),
        csv_allowed=True,
    )
