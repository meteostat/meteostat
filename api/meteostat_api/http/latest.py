"""
HTTP routes: latest observations
"""

from fastapi import APIRouter, Request
from fastapi.responses import Response

from meteostat_api.core import latest
from meteostat_api.core.models import LatestResponse
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES, NOT_FOUND_RESPONSE
from meteostat_api.http.params import (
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


@router.get("/stations/{station}/latest", response_model=LatestResponse)
def station_latest(
    request: Request,
    context: ContextDep,
    station: StationPath,
    parameters: ParametersQuery = None,
    units: UnitsQuery = None,
    timezone: TimezoneQuery = None,
    sources: SourcesQuery = None,
) -> Response:
    """
    Get a weather station's latest observations

    The newest value of each parameter within `MS_API_LATEST_MAX_AGE`
    (default 3 hours), based on Meteostat's real-time observations
    aggregated to hourly records (e.g. 08:50 counts towards 09:00).
    Parameters without a recent value are left out. `time` is the newest
    hour used; with `sources=true`, each value also has its own time and
    source. `data` is null if there's no recent data. Values are raw
    observations: not validated, and without model data.
    """
    return respond(
        request,
        latest.station_latest(context, station, parameters, units, timezone, sources),
    )
