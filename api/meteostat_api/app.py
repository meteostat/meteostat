"""
App factory

``create_app()`` builds the FastAPI application. Images built on top of the
Meteostat API image import it to add routes, middleware and data source
overrides (see README).
"""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from importlib.metadata import PackageNotFoundError, version

from fastapi import FastAPI


def _version() -> str:
    try:
        return version("meteostat-api")
    except PackageNotFoundError:  # pragma: no cover
        return "0.0.0"


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncIterator[None]:
    """
    Startup and shutdown

    TODO: load station meta data and inventory at startup and mark the
    instance as ready once they're available.
    """
    app.state.ready = True
    yield


def create_app() -> FastAPI:
    """
    Create the Meteostat API application
    """
    app = FastAPI(
        title="Meteostat API",
        description="Historical weather and climate data",
        version=_version(),
        lifespan=lifespan,
    )
    app.state.ready = False

    @app.get("/health", include_in_schema=False)
    async def health() -> dict:
        """
        Readiness check: passes once the instance can serve requests
        """
        return {"status": "ok" if app.state.ready else "starting"}

    return app
