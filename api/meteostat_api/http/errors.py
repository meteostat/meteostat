"""
HTTP errors

All errors use RFC 9457 problem details (``application/problem+json``):
``400`` for validation errors (instead of FastAPI's default ``422``), ``404``
for unknown resources and ``500`` without exception details.
"""

import logging
from http import HTTPStatus
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from meteostat_api.core.errors import CoreError, InvalidParam, ValidationError

logger = logging.getLogger("meteostat_api")

PROBLEM_JSON = "application/problem+json"


class InvalidParamModel(BaseModel):
    """
    An invalid request parameter
    """

    name: str = Field(examples=["parameters"])
    reason: str = Field(
        examples=["Invalid parameter 'dwpt' for daily data. Allowed values: ..."]
    )


class Problem(BaseModel):
    """
    RFC 9457 problem details
    """

    type: str = Field(default="about:blank", examples=["about:blank"])
    title: str = Field(examples=["Bad Request"])
    status: int = Field(examples=[400])
    detail: str | None = Field(
        default=None, examples=["'start' is required for daily data"]
    )
    invalid_params: list[InvalidParamModel] | None = None


def _phrase(status: int) -> str:
    """
    The reason phrase of a status code, or "Error" for codes HTTPStatus lacks
    """
    try:
        return HTTPStatus(status).phrase
    except ValueError:
        return "Error"


def problem(
    status: int,
    detail: str | None = None,
    invalid_params: list[InvalidParam] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    """
    Create a problem details response
    """
    body: dict[str, Any] = {
        "type": "about:blank",
        "title": _phrase(status),
        "status": status,
    }
    if detail:
        body["detail"] = detail
    if invalid_params:
        body["invalid_params"] = [
            {"name": p.name, "reason": p.reason} for p in invalid_params
        ]
    # Errors aren't cached
    headers = {**(headers or {}), "Cache-Control": "no-store"}
    return JSONResponse(
        body, status_code=status, media_type=PROBLEM_JSON, headers=headers
    )


def _param_name(loc: tuple[Any, ...]) -> str:
    """
    Get the parameter name from a FastAPI error location, e.g. ("query", "lat")
    """
    names = [str(part) for part in loc if part not in ("query", "path", "body")]
    return ".".join(names) or "request"


async def _core_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, CoreError)
    if exc.status >= 500:
        logger.error("Core error: %s", exc.detail)
        return problem(exc.status)
    invalid = exc.invalid_params if isinstance(exc, ValidationError) else None
    return problem(exc.status, exc.detail, invalid)


async def _request_validation_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, RequestValidationError)
    params = [
        InvalidParam(_param_name(tuple(error.get("loc", ()))), str(error.get("msg")))
        for error in exc.errors()
    ]
    first = params[0] if params else InvalidParam("request", "Invalid request")
    detail = f"Invalid value for '{first.name}': {first.reason}"
    return problem(400, detail, params)


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, StarletteHTTPException)
    phrase = _phrase(exc.status_code)
    detail = exc.detail if exc.detail and exc.detail != phrase else None
    return problem(exc.status_code, detail, headers=getattr(exc, "headers", None))


async def _unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    logger.exception(
        "Unexpected error on %s %s", request.method, request.url.path, exc_info=exc
    )
    return problem(500)


def install_error_handlers(app: FastAPI) -> None:
    """
    Register the problem details exception handlers
    """
    app.add_exception_handler(CoreError, _core_error)
    app.add_exception_handler(RequestValidationError, _request_validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected_error)


# OpenAPI documentation of error responses
ERROR_RESPONSES: dict[int | str, dict[str, Any]] = {
    400: {
        "model": Problem,
        "description": "Invalid parameters",
        "content": {PROBLEM_JSON: {}},
    },
    500: {
        "model": Problem,
        "description": "Internal error (without details)",
        "content": {PROBLEM_JSON: {}},
    },
}
NOT_FOUND_RESPONSE: dict[int | str, dict[str, Any]] = {
    404: {
        "model": Problem,
        "description": "Unknown resource",
        "content": {PROBLEM_JSON: {}},
    }
}
