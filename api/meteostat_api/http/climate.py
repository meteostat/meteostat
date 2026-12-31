"""
HTTP routes: climate analysis
"""

from fastapi import APIRouter
from fastapi.responses import Response

from meteostat_api.core import climate
from meteostat_api.core.models import TrendsResponse
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES, NOT_FOUND_RESPONSE
from meteostat_api.http.params import (
    AnnualEnd,
    AnnualStart,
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
    interpolated data change over time. Use a single station with a long
    record instead.
    """
    return respond(
        climate.station_trends(context, station, start, end, parameters, units, model)
    )
