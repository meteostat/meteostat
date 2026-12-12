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


class DataMeta(Model):
    """
    Meta data of data responses
    """

    units: dict[str, str] = Field(
        description="Unit of each returned parameter",
        examples=[{"temp": "°C", "prcp": "mm"}],
    )
    attribution: str = Field(
        description="Attribution of all providers that contributed to the data",
        examples=["Meteostat, Deutscher Wetterdienst"],
    )
    licenses: list[License] = Field(
        description="Licenses of the providers that contributed to the data"
    )


class Parameter(Model):
    """
    A meteorological parameter
    """

    id: str = Field(examples=["temp"])
    name: str = Field(examples=["Air Temperature"])
    unit: str | None = Field(
        description="Unit in the requested unit system", examples=["°C"]
    )
    type: str = Field(description="Data type: float or integer", examples=["float"])
    granularities: list[str] = Field(
        description="Granularities which offer the parameter",
        examples=[["hourly", "daily", "monthly", "normals"]],
    )


class ParametersResponse(Response):
    """
    Meteorological parameters
    """

    meta: EmptyMeta
    data: list[Parameter]


class ProviderLicense(License):
    """
    A provider's license
    """

    attribution: str | None = Field(default=None, examples=["Deutscher Wetterdienst"])


class Provider(Model):
    """
    A data provider
    """

    id: str = Field(examples=["dwd_hourly"])
    name: str = Field(examples=["DWD Hourly"])
    granularity: str = Field(examples=["hourly"])
    grade: str | None = Field(
        description="Data quality: record, observation, analysis or forecast "
        "(analysis and forecast are model data)",
        examples=["record"],
    )
    license: ProviderLicense | None = None
    start: str = Field(
        description="Start of the data (YYYY-MM-DD)", examples=["1939-01-01"]
    )
    end: str | None = Field(
        description="End of the data (YYYY-MM-DD), null if ongoing", examples=[None]
    )
    countries: list[str] | None = Field(
        description="Countries covered (ISO 3166-1 alpha-2), null if worldwide",
        examples=[["DE"]],
    )
    parameters: list[str] = Field(examples=[["temp", "prcp"]])


class ProvidersResponse(Response):
    """
    Data providers
    """

    meta: EmptyMeta
    data: list[Provider]
