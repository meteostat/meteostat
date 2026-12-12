"""
App factory

``create_app()`` builds the FastAPI application, with the MCP server mounted
at ``/mcp``. Images built on top of the Meteostat API image import it to add
routes, middleware, MCP tools and data sources (see README).
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastmcp.utilities.lifespan import combine_lifespans
from starlette.types import ASGIApp, Receive, Scope, Send

from meteostat_api.config import Settings
from meteostat_api.http.errors import install_error_handlers
from meteostat_api.mcp import create_mcp
from meteostat_api.sources.library import configure_user_agent
from meteostat_api.version import VERSION

MCP_PATH = "/mcp"


class _MCPPath:
    """
    Serve the MCP endpoint at ``/mcp`` without a redirect to ``/mcp/``
    """

    def __init__(self, app: ASGIApp) -> None:
        self.app = app

    async def __call__(self, scope: Scope, receive: Receive, send: Send) -> None:
        if scope["type"] == "http" and scope["path"] == MCP_PATH:
            scope = dict(scope, path=f"{MCP_PATH}/", raw_path=f"{MCP_PATH}/".encode())
        await self.app(scope, receive, send)


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Startup and shutdown

    TODO: load station meta data and inventory at startup and mark the
    instance as ready once they're available.
    """
    app.state.ready = True
    yield


def create_app(settings: Settings | None = None) -> FastAPI:
    """
    Create the Meteostat API application

    Parameters
    ----------
    settings : Settings, optional
        Settings of the Meteostat API. Defaults to the ``MS_API_*``
        environment variables.
    """
    settings = settings or Settings.from_env()
    configure_user_agent(VERSION)

    mcp = create_mcp() if settings.mcp else None
    mcp_app = mcp.http_app(path="/", stateless_http=True) if mcp else None
    lifespans = [lifespan] + ([mcp_app.lifespan] if mcp_app else [])

    app = FastAPI(
        title="Meteostat API",
        description="Historical weather and climate data",
        version=VERSION,
        lifespan=combine_lifespans(*lifespans),
    )
    app.state.ready = False
    app.state.mcp = mcp

    install_error_handlers(app)

    @app.get("/health", include_in_schema=False)
    async def health() -> dict:
        """
        Readiness check: passes once the instance can serve requests
        """
        return {"status": "ok" if app.state.ready else "starting"}

    if mcp_app:
        app.mount(MCP_PATH, mcp_app)
        app.add_middleware(_MCPPath)

    return app
