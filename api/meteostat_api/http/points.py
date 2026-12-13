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
    NormalsStart,
    ParametersQuery,
    SourcesQuery,
    TimezoneQuery,
    UnitsQuery,
)
from meteostat_api.http.responses import respond

router = APIRouter(tags=["Points"], responses=ERROR_RESPONSES)

INTERPOLATION = """

Interpolated from up to `MS_API_POINT_STATIONS` (default 5) weather stations
within `MS_API_POINT_RADIUS` (default 50 km) using the library's
interpolation. Coordinates are rounded to 3 decimals; `meta.location` has the
rounded coordinates and `meta.stations` the nearby stations interpolated
from, with their distance.
"""


@router.get(
    "/point/hourly",
    response_model=PointTimeSeriesResponse,
    description="Times are returned as ISO 8601 datetimes with offset in "
    "`timezone`." + INTERPOLATION,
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
) -> Response:
    """
    Get hourly data for a point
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
        ),
    )


@router.get(
    "/point/daily",
    response_model=PointTimeSeriesResponse,
    description=INTERPOLATION.strip(),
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
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get daily data for a point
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
        ),
    )


@router.get(
    "/point/monthly",
    response_model=PointTimeSeriesResponse,
    description=INTERPOLATION.strip(),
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
    timezone: HiddenTimezoneQuery = None,
) -> Response:
    """
    Get monthly data for a point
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
        ),
    )


@router.get(
    "/point/normals",
    response_model=PointNormalsResponse,
    description="One row per month (`time` 1-12), with `meta.period` and "
    "`meta.completeness` like the station endpoint." + INTERPOLATION,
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
    """
    return respond(
        points.point_normals(
            context, lat, lon, elevation, start, end, parameters, units, model
        ),
    )
