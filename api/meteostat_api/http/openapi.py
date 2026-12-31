"""
OpenAPI schema

Summaries come from the first line of each route's docstring. FastAPI's
default ``422`` responses are replaced by ``400`` problem details, so they're
removed from the schema.
"""

from typing import Any

from fastapi import FastAPI
from fastapi.openapi.utils import get_openapi
from fastapi.routing import APIRoute

DESCRIPTION = """\
Historical weather and climate data from [Meteostat](https://meteostat.net):
weather stations, hourly, daily, monthly and annual data and climate
normals, for weather stations and for any location (computed from nearby
weather stations).

- Successful responses are JSON objects with `meta` and `data`.
- Errors use RFC 9457 problem details (`application/problem+json`): `400`
  for invalid parameters (with `invalid_params`), `404` for unknown
  resources.
- An MCP server with the same functionality is served at `/mcp`.

Data is provided under the licenses of the contributing providers (see
`meta.attribution` and `meta.licenses`).
"""

TAGS = [
    {
        "name": "Weather stations",
        "description": "Station meta data, inventories and time series of "
        "weather stations",
    },
    {
        "name": "Points",
        "description": "Weather data for any location, computed from nearby "
        "weather stations",
    },
    {
        "name": "Meta information",
        "description": "Meteorological parameters and data providers",
    },
    {"name": "Health", "description": "Readiness check"},
]


def _summarize(app: FastAPI) -> None:
    """
    Use the first line of each route's description as its summary
    """
    for route in app.routes:
        if not isinstance(route, APIRoute) or route.summary:
            continue
        summary, _, rest = (route.description or "").strip().partition("\n")
        route.summary = summary.strip() or None
        route.description = rest.strip()


def _without_422(schema: dict[str, Any]) -> dict[str, Any]:
    for path in schema.get("paths", {}).values():
        for operation in path.values():
            operation.get("responses", {}).pop("422", None)
    components = schema.get("components", {}).get("schemas", {})
    for name in ("HTTPValidationError", "ValidationError"):
        components.pop(name, None)
    return schema


def configure_openapi(app: FastAPI) -> None:
    """
    Customize the app's OpenAPI schema (call after adding the routes)
    """
    _summarize(app)

    def openapi() -> dict[str, Any]:
        if app.openapi_schema is None:
            # Routes added by extensions after create_app()
            _summarize(app)
            schema = get_openapi(
                title=app.title,
                version=app.version,
                summary=app.summary,
                description=app.description,
                routes=app.routes,
                tags=app.openapi_tags,
                license_info=app.license_info,
                contact=app.contact,
            )
            app.openapi_schema = _without_422(schema)
        return app.openapi_schema

    app.openapi = openapi  # type: ignore[method-assign]
