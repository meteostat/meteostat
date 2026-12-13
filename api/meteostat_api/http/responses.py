"""
Response formatting

Core responses are returned as JSON with a ``Cache-Control`` header from
their caching hint.
"""

from fastapi.responses import JSONResponse

from meteostat_api.core.models import Response as CoreResponse
from meteostat_api.core.models import dump

NO_STORE = {"Cache-Control": "no-store"}


def respond(response: CoreResponse) -> JSONResponse:
    """
    Serialize a core response as JSON
    """
    return JSONResponse(dump(response), headers=cache_headers(response.max_age))


def cache_headers(max_age: int | None) -> dict[str, str]:
    """
    Cache-Control header for a caching hint of the core
    """
    if max_age is None:
        return {}
    if max_age <= 0:
        return dict(NO_STORE)
    return {"Cache-Control": f"public, max-age={max_age}"}
