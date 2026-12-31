"""
HTTP routes: weather station time series
"""

from fastapi import APIRouter
from fastapi.responses import Response

from meteostat_api.core import timeseries
from meteostat_api.core.catalog import Granularity
from meteostat_api.core.models import NormalsResponse, TimeSeriesResponse
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES, NOT_FOUND_RESPONSE
from meteostat_api.http.params import (
    AnnualEnd,
    AnnualStart,
    DailyEnd,
    DailyStart,
    HiddenTimezoneQuery,
    HourlyEnd,
    HourlyStart,
    ModelQuery,
    MonthlyEnd,
    MonthlyStart,
    NormalsEnd,
    NormalsQuery,
    NormalsStart,
    ParametersQuery,
    SourcesQuery,
    StationPath,
    TimezoneQuery,
    UnitsQuery,
)
from meteostat_api.http.responses import respond

router = APIRouter(
    tags=["Weather stations"],
    responses={**ERROR_RESPONSES, **NOT_FOUND_RESPONSE},
)


@router.get(
    "/stations/{station}/hourly",
    response_model=TimeSeriesResponse,
)
def station_hourly(
    context: ContextDep,
    station: StationPath,
    start: HourlyStart = None,
    end: HourlyEnd = None,
    timezone: TimezoneQuery = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    normals: NormalsQuery = None,
) -> Response:
    """
    Get a weather station's hourly data

    Times are returned as ISO 8601 datetimes with offset in `timezone`.
    Hourly data of the last three days is completed with real-time
    observations.
    """
    return respond(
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
            normals,
        ),
    )


@router.get(
    "/stations/{station}/daily",
    response_model=TimeSeriesResponse,
)
def station_daily(
    context: ContextDep,
    station: StationPath,
    start: DailyStart = None,
    end: DailyEnd = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    normals: NormalsQuery = None,
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get a weather station's daily data
    """
    return respond(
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
            normals,
        ),
    )


@router.get(
    "/stations/{station}/monthly",
    response_model=TimeSeriesResponse,
)
def station_monthly(
    context: ContextDep,
    station: StationPath,
    start: MonthlyStart = None,
    end: MonthlyEnd = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    normals: NormalsQuery = None,
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get a weather station's monthly data
    """
    return respond(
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
            normals,
        ),
    )


@router.get(
    "/stations/{station}/annual",
    response_model=TimeSeriesResponse,
)
def station_annual(
    context: ContextDep,
    station: StationPath,
    start: AnnualStart = None,
    end: AnnualEnd = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    normals: NormalsQuery = None,
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get a weather station's annual data

    Aggregated from monthly data: the mean of the monthly temperatures and
    air pressure, the total precipitation and sunshine duration, and the
    absolute temperature extremes. Only years with data for all twelve months
    have a value, so the current year isn't included.
    """
    return respond(
        timeseries.station_timeseries(
            context,
            station,
            Granularity.ANNUAL,
            start,
            end,
            parameters,
            units,
            model,
            timezone,
            sources,
            normals,
        ),
    )


@router.get(
    "/stations/{station}/annual",
    response_model=TimeSeriesResponse,
)
def station_annual(
    context: ContextDep,
    station: StationPath,
    start: AnnualStart = None,
    end: AnnualEnd = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get a weather station's annual data

    Aggregated from monthly data: the mean of the monthly temperatures and
    air pressure, the total precipitation and sunshine duration, and the
    absolute temperature extremes. Only years with data for all twelve months
    have a value, so the current year isn't included.
    """
    return respond(
        timeseries.station_timeseries(
            context,
            station,
            Granularity.ANNUAL,
            start,
            end,
            parameters,
            units,
            model,
            timezone,
            sources,
        ),
    )


@router.get(
    "/stations/{station}/normals",
    response_model=NormalsResponse,
)
def station_normals(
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
    percent. `meta.climate` is the Köppen-Geiger climate class. Periods shorter than `MS_API_NORMALS_MIN_YEARS` (default 10)
    return no data.
    """
    return respond(
        timeseries.station_normals(
            context, station, start, end, parameters, units, model
        ),
    )
