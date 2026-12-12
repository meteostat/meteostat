"""
Core exceptions

The HTTP API turns them into RFC 9457 problem responses, the MCP server into
tool errors with the same ``detail`` text.
"""

from dataclasses import dataclass


@dataclass(frozen=True)
class InvalidParam:
    """
    An invalid request parameter or tool argument
    """

    name: str
    reason: str


class CoreError(Exception):
    """
    Base class of all errors the core raises on purpose
    """

    status: int = 500
    title: str = "Internal Server Error"

    def __init__(self, detail: str) -> None:
        super().__init__(detail)
        self.detail = detail


class NotFoundError(CoreError):
    """
    An unknown resource, e.g. an unknown weather station
    """

    status = 404
    title = "Not Found"


class ValidationError(CoreError):
    """
    Invalid request parameters or tool arguments
    """

    status = 400
    title = "Bad Request"

    def __init__(
        self, detail: str, invalid_params: list[InvalidParam] | None = None
    ) -> None:
        super().__init__(detail)
        self.invalid_params = invalid_params or []

    @classmethod
    def param(cls, name: str, reason: str) -> "ValidationError":
        """
        Create an error for a single invalid parameter
        """
        return cls(reason, [InvalidParam(name, reason)])
