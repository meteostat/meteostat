"""
HTTP routes: climate analysis
"""

from fastapi import APIRouter
from fastapi.responses import Response

from meteostat_api.core import climate
from meteostat_api.core.models import ReferenceStationResponse, TrendsResponse
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES, NOT_FOUND_RESPONSE
from meteostat_api.http.params import (
    AnnualEnd,
    AnnualStart,
    ElevationQuery,
    LatQuery,
    LonQuery,
    ModelQuery,
    ParametersQuery,
    StationPath,
    UnitsQuery,
)
from meteostat_api.http.responses import respond

router = APIRouter(responses=ERROR_RESPONSES)


@router.get(
    "/stations/{station}/trends",
    response_model=TrendsResponse,
    responses=NOT_FOUND_RESPONSE,
    tags=["Weather stations"],
)
def station_trends(
    context: ContextDep,
    station: StationPath,
    start: AnnualStart = None,
    end: AnnualEnd = None,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    model: ModelQuery = None,
) -> Response:
    """
    Get the linear trends of a weather station's annual data

    One object per parameter which has at least 30 years with data: the
    change per decade, the values of the trend line in the first and last
    year, and whether the trend is significant.

    There are no trends for points, as the stations which contribute to
    interpolated data change over time. Use `/point/reference` to find a
    station with a long record.
    """
    return respond(
        climate.station_trends(context, station, start, end, parameters, units, model)
    )


@router.get(
    "/stations/{station}/reference",
    response_model=ReferenceStationResponse,
    responses=NOT_FOUND_RESPONSE,
    tags=["Weather stations"],
)
def station_reference(context: ContextDep, station: StationPath) -> Response:
    """
    Find a station with a long record near a weather station

    For comparisons over time, if a station's own record is too short. Never
    returns the station itself. See `/point/reference`.
    """
    return respond(climate.station_reference(context, station))


@router.get(
    "/point/reference",
    response_model=ReferenceStationResponse,
    tags=["Points"],
)
def point_reference(
    context: ContextDep,
    lat: LatQuery = None,
    lon: LonQuery = None,
    elevation: ElevationQuery = None,
) -> Response:
    """
    Find a station with a long record near a point

    Which stations contribute to interpolated data changes over the decades,
    which looks like warming or cooling. Use this station's data for trends,
    records and other comparisons over time.

    The station has at least 30 years of measured temperatures, covers the
    current reference period (1991-2020), is still active, and is within
    `MS_API_POINT_RADIUS` (default 100 km) at a similar elevation. `data` is
    null if there is none.
    """
    return respond(climate.point_reference(context, lat, lon, elevation))
