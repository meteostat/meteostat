"""
HTTP routes: point data

Weather data for any location, computed from nearby weather stations.
"""

from fastapi import APIRouter
from fastapi.responses import Response

from meteostat_api.core import points
from meteostat_api.core.catalog import Granularity
from meteostat_api.core.models import (
    PointNormalsResponse,
    PointTimeSeriesResponse,
)
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES
from meteostat_api.http.params import (
    AnnualEnd,
    AnnualStart,
    DailyEnd,
    DailyStart,
    ElevationQuery,
    HiddenTimezoneQuery,
    HourlyEnd,
    HourlyStart,
    LatQuery,
    LonQuery,
    ModelQuery,
    MonthlyEnd,
    MonthlyStart,
    NormalsEnd,
    NormalsQuery,
    NormalsStart,
    ParametersQuery,
    SourcesQuery,
    TimezoneQuery,
    UnitsQuery,
)
from meteostat_api.http.responses import respond

router = APIRouter(tags=["Points"], responses=ERROR_RESPONSES)


@router.get(
    "/point/hourly",
    response_model=PointTimeSeriesResponse,
)
def point_hourly(
    context: ContextDep,
    lat: LatQuery = None,
    lon: LonQuery = None,
    elevation: ElevationQuery = None,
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
    Get hourly data for a point

    Times are returned as ISO 8601 datetimes with offset in `timezone`.

    Interpolated from the nearest `MS_API_POINT_STATIONS` (default 10)
    weather stations within `MS_API_POINT_RADIUS` (default 100 km) that have
    data for the request, using the library's interpolation. Coordinates are rounded to 3 decimals:
    `meta.location` has the rounded coordinates and `meta.stations` the
    stations used, with their distance in meters.
    """
    return respond(
        points.point_timeseries(
            context,
            lat,
            lon,
            elevation,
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
    "/point/daily",
    response_model=PointTimeSeriesResponse,
)
def point_daily(
    context: ContextDep,
    lat: LatQuery = None,
    lon: LonQuery = None,
    elevation: ElevationQuery = None,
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
    Get daily data for a point

    Interpolated from the nearest `MS_API_POINT_STATIONS` (default 10)
    weather stations within `MS_API_POINT_RADIUS` (default 100 km) that have
    data for the request, using the library's interpolation. Coordinates are rounded to 3 decimals:
    `meta.location` has the rounded coordinates and `meta.stations` the
    stations used, with their distance in meters.
    """
    return respond(
        points.point_timeseries(
            context,
            lat,
            lon,
            elevation,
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
    "/point/monthly",
    response_model=PointTimeSeriesResponse,
)
def point_monthly(
    context: ContextDep,
    lat: LatQuery = None,
    lon: LonQuery = None,
    elevation: ElevationQuery = None,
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
    Get monthly data for a point

    Interpolated from the nearest `MS_API_POINT_STATIONS` (default 10)
    weather stations within `MS_API_POINT_RADIUS` (default 100 km) that have
    data for the request, using the library's interpolation. Coordinates are rounded to 3 decimals:
    `meta.location` has the rounded coordinates and `meta.stations` the
    stations used, with their distance in meters.
    """
    return respond(
        points.point_timeseries(
            context,
            lat,
            lon,
            elevation,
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
    "/point/annual",
    response_model=PointTimeSeriesResponse,
)
def point_annual(
    context: ContextDep,
    lat: LatQuery = None,
    lon: LonQuery = None,
    elevation: ElevationQuery = None,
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
    Get annual data for a point

    Aggregated from monthly data: the mean of the monthly temperatures and
    air pressure, the total precipitation and sunshine duration, and the
    absolute temperature extremes. Only years with data for all twelve months
    have a value, so the current year isn't included.

    Interpolated from the nearest `MS_API_POINT_STATIONS` (default 10)
    weather stations within `MS_API_POINT_RADIUS` (default 100 km) that have
    data for the request, using the library's interpolation. Coordinates are rounded to 3 decimals:
    `meta.location` has the rounded coordinates and `meta.stations` the
    stations used, with their distance in meters.
    """
    return respond(
        points.point_timeseries(
            context,
            lat,
            lon,
            elevation,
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
    "/point/annual",
    response_model=PointTimeSeriesResponse,
)
def point_annual(
    context: ContextDep,
    lat: LatQuery = None,
    lon: LonQuery = None,
    elevation: ElevationQuery = None,
    start: AnnualStart = None,
    end: AnnualEnd = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
    sources: SourcesQuery = None,
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get annual data for a point

    Aggregated from monthly data: the mean of the monthly temperatures and
    air pressure, the total precipitation and sunshine duration, and the
    absolute temperature extremes. Only years with data for all twelve months
    have a value, so the current year isn't included.

    Interpolated from the nearest `MS_API_POINT_STATIONS` (default 10)
    weather stations within `MS_API_POINT_RADIUS` (default 100 km) that have
    data for the request, using the library's interpolation. Coordinates are rounded to 3 decimals:
    `meta.location` has the rounded coordinates and `meta.stations` the
    stations used, with their distance in meters.
    """
    return respond(
        points.point_timeseries(
            context,
            lat,
            lon,
            elevation,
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
    "/point/normals",
    response_model=PointNormalsResponse,
)
def point_normals(
    context: ContextDep,
    lat: LatQuery = None,
    lon: LonQuery = None,
    elevation: ElevationQuery = None,
    start: NormalsStart = None,
    end: NormalsEnd = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
) -> Response:
    """
    Get climate normals for a point

    One row per month (`time` 1-12), with `meta.period` and
    `meta.completeness` and `meta.climate` like the station endpoint.

    Interpolated from the nearest `MS_API_POINT_STATIONS` (default 10)
    weather stations within `MS_API_POINT_RADIUS` (default 100 km) that have
    data for the request, using the library's interpolation. Coordinates are rounded to 3 decimals:
    `meta.location` has the rounded coordinates and `meta.stations` the
    stations used, with their distance in meters.
    """
    return respond(
        points.point_normals(
            context, lat, lon, elevation, start, end, parameters, units, model
        ),
    )
