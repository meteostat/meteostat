"""
MCP errors

Core exceptions become tool errors with the same ``detail`` text as the
HTTP API's problem responses. Unexpected errors are masked by the server
(``mask_error_details=True``), like ``500`` responses.
"""

import functools
import inspect
from collections.abc import Callable
from typing import Any, TypeVar

from fastmcp.exceptions import ToolError

from meteostat_api.core.errors import CoreError

F = TypeVar("F", bound=Callable[..., Any])


def map_errors(fn: F) -> F:
    """
    Turn core exceptions raised by a tool (sync or async) into tool errors
    """
    if inspect.iscoroutinefunction(fn):

        @functools.wraps(fn)
        async def async_wrapper(*args: Any, **kwargs: Any) -> Any:
            try:
                return await fn(*args, **kwargs)
            except CoreError as exc:
                if exc.status >= 500:
                    raise
                raise ToolError(exc.detail) from None

        return async_wrapper  # type: ignore[return-value]

    @functools.wraps(fn)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return fn(*args, **kwargs)
        except CoreError as exc:
            if exc.status >= 500:
                raise
            raise ToolError(exc.detail) from None

    return wrapper  # type: ignore[return-value]
