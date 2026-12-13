"""
HTTP routes: weather station time series
"""

from fastapi import APIRouter, Request
from fastapi.responses import Response

from meteostat_api.core import timeseries
from meteostat_api.core.catalog import Granularity
from meteostat_api.core.models import NormalsResponse, TimeSeriesResponse
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES, NOT_FOUND_RESPONSE
from meteostat_api.http.params import (
    DailyEnd,
    DailyStart,
    HiddenTimezoneQuery,
    HourlyEnd,
    HourlyStart,
    ModelQuery,
    MonthlyEnd,
    MonthlyStart,
    NormalsEnd,
    NormalsStart,
    ParametersQuery,
    SourcesQuery,
    StationPath,
    TimezoneQuery,
    UnitsQuery,
)
from meteostat_api.http.responses import CSV_RESPONSE, respond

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
    start: HourlyStart = None,
    end: HourlyEnd = None,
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
    start: DailyStart = None,
    end: DailyEnd = None,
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
    start: MonthlyStart = None,
    end: MonthlyEnd = None,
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
    start: NormalsStart = None,
    end: NormalsEnd = None,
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
