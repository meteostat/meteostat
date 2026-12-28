"""
App factory

``create_app()`` builds the FastAPI application, with the MCP server at
``/mcp`` (``app.mcp()``). Images built on top of the Meteostat API image
import it to add routes, middleware, MCP tools and data sources (see README).
"""

import asyncio
import logging
from collections.abc import AsyncIterator, Iterator
from contextlib import asynccontextmanager, contextmanager, suppress

import anyio.to_thread
import fastmcp
from fastapi import FastAPI
from fastapi.responses import JSONResponse
from fastmcp import FastMCP
from starlette.types import ASGIApp, Receive, Scope, Send

from meteostat_api import mcp as mcp_server
from meteostat_api.config import Settings
from meteostat_api.core.context import Context
from meteostat_api.http import meta as meta_routes
from meteostat_api.http import points as point_routes
from meteostat_api.http import stations as station_routes
from meteostat_api.http import timeseries as timeseries_routes
from meteostat_api.http import openapi
from meteostat_api.http.errors import install_error_handlers
from meteostat_api.http.middleware import HeadMiddleware
from meteostat_api.sources import Sources
from meteostat_api.sources.library import configure_user_agent
from meteostat_api.version import VERSION

logger = logging.getLogger("meteostat_api")

MCP_PATH = "/mcp"

# Delays between attempts to load the data sources at startup (seconds)
RETRY_DELAYS = (1, 2, 5, 10, 30)


class _MCPPath:
    """
    Serve the MCP endpoint at ``/mcp/`` too, without a redirect to ``/mcp``
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"] == f"{MCP_PATH}/":
            scope = dict(scope, path=MCP_PATH, raw_path=MCP_PATH.encode())
        await self.app(scope, receive, send)


@contextmanager
def _any_host_and_origin() -> Iterator[None]:
    """
    Accept any ``Host`` and ``Origin`` header at the MCP endpoint

    ``app.mcp()`` validates them, so that only local hosts and
    ``FASTAPI_PUBLIC_URL`` reach the server. The Meteostat API is deployed
    behind arbitrary hostnames and serves public, read-only data without
    sessions, so it keeps accepting all of them, unless the guard is turned
    on explicitly with ``FASTMCP_HTTP_HOST_ORIGIN_PROTECTION``.
    """
    settings = fastmcp.settings
    if settings.http_host_origin_protection:
        yield
        return
    hosts, origins = settings.http_allowed_hosts, settings.http_allowed_origins
    settings.http_allowed_hosts = settings.http_allowed_origins = ["*"]
    try:
        yield
    finally:
        settings.http_allowed_hosts, settings.http_allowed_origins = hosts, origins


def _create_mcp(app: FastAPI, context: Context) -> FastMCP:
    """
    Serve the MCP server at ``/mcp``, in the app's process and lifespan
    """
    with _any_host_and_origin():
        mcp = app.mcp(MCP_PATH, **mcp_server.server_options(context))
    mcp_server.register(mcp, context.settings)
    app.add_middleware(_MCPPath)
    return mcp


async def _load(app: FastAPI) -> None:
    """
    Load the data sources in the background and mark the app as ready
    """
    sources: Sources = app.state.context.sources
    attempt = 0
    for source in sources.loadable():
        while True:
            try:
                await anyio.to_thread.run_sync(source.load)
                break
            except Exception:
                delay = RETRY_DELAYS[min(attempt, len(RETRY_DELAYS) - 1)]
                attempt += 1
                logger.exception(
                    "Failed to load %s, retrying in %s s",
                    type(source).__name__,
                    delay,
                )
                await asyncio.sleep(delay)
    app.state.ready = True
    logger.info("Meteostat API is ready")


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Startup and shutdown

    Loads station meta data and inventory in the background. The app is
    ready (see ``/health``) once they're available.
    """
    task = asyncio.create_task(_load(app))
    try:
        yield
    finally:
        task.cancel()
        with suppress(asyncio.CancelledError):
            await task


def create_app(
    sources: Sources | None = None, settings: Settings | None = None
) -> FastAPI:
    """
    Create the Meteostat API application

    Parameters
    ----------
    sources : Sources, optional
        Data sources. Sources which aren't given use the default
        implementations based on the Meteostat Python library.
    settings : Settings, optional
        Settings of the Meteostat API. Defaults to the ``MS_API_*``
        environment variables.
    """
    settings = settings or Settings.from_env()
    sources = sources or Sources()
    context = Context(sources=sources, settings=settings)
    configure_user_agent(VERSION)

    app = FastAPI(
        title="Meteostat API",
        summary="Historical weather and climate data",
        description=openapi.DESCRIPTION,
        version=VERSION,
        openapi_tags=openapi.TAGS,
        license_info={"name": "MIT", "identifier": "MIT"},
        contact={"name": "Meteostat", "url": "https://meteostat.net"},
        lifespan=lifespan,
    )
    app.state.ready = False
    app.state.context = context

    install_error_handlers(app)
    app.include_router(meta_routes.router)
    app.include_router(station_routes.router)
    app.include_router(timeseries_routes.router)
    app.include_router(point_routes.router)

    @app.get(
        "/health",
        tags=["Health"],
        responses={
            200: {
                "description": "Ready",
                "content": {"application/json": {"example": {"status": "ok"}}},
            },
            503: {
                "description": "Starting: loading stations and inventory",
                "content": {"application/json": {"example": {"status": "starting"}}},
            },
        },
    )
    async def health() -> JSONResponse:
        """
        Readiness check

        Returns 200 once the instance can serve requests (both the HTTP API
        and the MCP server), and 503 while it loads the weather stations and
        their inventory at startup.
        """
        headers = {"Cache-Control": "no-store"}
        if app.state.ready:
            return JSONResponse({"status": "ok"}, headers=headers)
        return JSONResponse({"status": "starting"}, status_code=503, headers=headers)

    openapi.configure_openapi(app)

    app.state.mcp = _create_mcp(app, context) if settings.mcp else None
    app.add_middleware(HeadMiddleware, mcp_path=MCP_PATH)

    return app
