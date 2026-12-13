"""
FastAPI dependencies
"""

from typing import Annotated

from fastapi import Depends, Request

from meteostat_api.core.context import Context


def get_context(request: Request) -> Context:
    """
    The app's core context (data sources and settings)
    """
    return request.app.state.context


ContextDep = Annotated[Context, Depends(get_context)]
