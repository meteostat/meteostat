"""
Response models

The same Pydantic models define the OpenAPI schema of the HTTP API and the
output schema of the MCP tools. Successful responses are objects with two
keys, ``meta`` and ``data``.

Fields which don't apply to a response are left unset and not serialized
(see ``dump()``), while ``None`` values which are set (e.g. a missing
measurement) are kept as ``null``.
"""

from typing import Any

from pydantic import BaseModel, ConfigDict, Field, PrivateAttr


class Model(BaseModel):
    """
    Base class of all response models
    """

    model_config = ConfigDict(extra="forbid")


class Response(Model):
    """
    Base class of all responses: ``{"meta": {...}, "data": ...}``
    """

    # Caching hint in seconds, used for the HTTP Cache-Control header
    _max_age: int | None = PrivateAttr(default=None)

    @property
    def max_age(self) -> int | None:
        """
        How long the response may be cached, in seconds
        """
        return self._max_age

    def cache(self, max_age: int | None) -> "Response":
        """
        Set the caching hint and return the response
        """
        self._max_age = max_age
        return self


class EmptyMeta(Model):
    """
    Meta data of responses without meta information
    """


class License(Model):
    """
    A data license
    """

    name: str | None = Field(default=None, examples=["CC BY 4.0"])
    url: str | None = Field(
        default=None, examples=["https://creativecommons.org/licenses/by/4.0/"]
    )
    commercial: bool = Field(description="Whether commercial use is allowed")


def dump(model: BaseModel) -> dict[str, Any]:
    """
    Serialize a response to JSON-compatible Python objects

    Used by both interfaces, so they return exactly the same data.
    """
    return model.model_dump(mode="json", exclude_unset=True)
