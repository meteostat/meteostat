"""
HTTP routes: meta information
"""

from fastapi import APIRouter, Request
from fastapi.responses import Response

from meteostat_api.core import meta
from meteostat_api.core.models import ParametersResponse, ProvidersResponse
from meteostat_api.http.dependencies import ContextDep
from meteostat_api.http.errors import ERROR_RESPONSES
from meteostat_api.http.params import UnitsQuery
from meteostat_api.http.responses import respond

router = APIRouter(tags=["Meta information"], responses=ERROR_RESPONSES)


@router.get("/parameters", response_model=ParametersResponse)
def list_parameters(
    request: Request,
    context: ContextDep,
    units: UnitsQuery = None,
) -> Response:
    """
    List meteorological parameters

    Every meteorological parameter with name, unit and data type, once per
    granularity that offers it. This defines the allowed values of
    `parameters` per granularity.
    """
    return respond(request, meta.list_parameters(context, units))


@router.get("/providers", response_model=ProvidersResponse)
def list_providers(request: Request, context: ContextDep) -> Response:
    """
    List data providers

    Every data provider with name, license, data quality grade and coverage.
    """
    return respond(request, meta.list_providers(context))
