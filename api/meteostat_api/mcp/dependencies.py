"""
FastMCP dependencies
"""

from collections.abc import Callable

from fastmcp.dependencies import Depends

from meteostat_api.core.context import Context


def context_dependency(context: Context) -> object:
    """
    A dependency which provides the app's core context to tools

    Parameters using it are hidden from the tool's input schema.
    """
    provide: Callable[[], Context] = lambda: context  # noqa: E731
    return Depends(provide)
