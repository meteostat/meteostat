"""
Response models

The same Pydantic models define the OpenAPI schema of the HTTP API and the
output schema of the MCP tools. Successful responses are objects with two
keys, ``meta`` and ``data``.

Fields which don't apply to a response are left unset and not serialized
(see ``dump()``), while ``None`` values which are set (e.g. a missing
measurement) are kept as ``null``.
"""

from typing import Any, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    PrivateAttr,
    SerializerFunctionWrapHandler,
    model_serializer,
)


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

    def cache(self, max_age: int | None) -> Self:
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
    A meteorological parameter of a granularity
    """

    id: str = Field(examples=["temp"])
    granularity: str = Field(
        description="Granularity which offers the parameter", examples=["hourly"]
    )
    name: str = Field(examples=["Air Temperature"])
    unit: str | None = Field(
        description="Unit in the requested unit system", examples=["°C"]
    )
    type: str = Field(description="Data type: float or integer", examples=["float"])
    codes: dict[str, str] | None = Field(
        default=None,
        description="Labels of coded values, e.g. weather condition codes (coco)",
        examples=[{"1": "Clear", "2": "Fair"}],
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
    requires: list[str | list[str]] = Field(
        description="Station fields the provider needs (e.g. "
        '"identifiers.national" or "latitude"). Every entry is required; '
        "an entry that is a list names alternatives of which at least one is "
        "required",
        examples=[["latitude", "longitude"]],
    )


class ProvidersResponse(Response):
    """
    Data providers
    """

    meta: EmptyMeta
    data: list[Provider]


class InventoryRow(Model):
    """
    Data availability of a station for one provider and parameter
    """

    provider: str = Field(examples=["dwd_hourly"])
    parameter: str = Field(examples=["temp"])
    start: str | None = Field(
        description="First date (YYYY-MM-DD)", examples=["1949-01-01"]
    )
    end: str | None = Field(
        description="Last date (YYYY-MM-DD)", examples=["2026-12-09"]
    )
    completeness: int | None = Field(
        description="Share of available data in percent (0-100)", examples=[98]
    )


class Station(Model):
    """
    A weather station

    Fields which aren't requested through ``fields`` are left out.
    """

    id: str = Field(description="Meteostat station ID", examples=["10637"])
    name: str | None = Field(
        default=None, description="English name", examples=["Frankfurt Airport"]
    )
    names: dict[str, str] | None = Field(
        default=None,
        description="Non-English names by language (ISO 639-1)",
        examples=[{"de": "Frankfurt Flughafen"}],
    )
    country: str | None = Field(
        default=None, description="ISO 3166-1 alpha-2 country code", examples=["DE"]
    )
    region: str | None = Field(
        default=None,
        description="Region code (ISO 3166-2 subdivision, without country)",
        examples=["HE"],
    )
    latitude: float | None = Field(default=None, examples=[50.05])
    longitude: float | None = Field(default=None, examples=[8.6])
    elevation: int | None = Field(default=None, description="Meters", examples=[111])
    timezone: str | None = Field(default=None, examples=["Europe/Berlin"])
    identifiers: dict[str, str] | None = Field(
        default=None,
        description="Identifiers, e.g. wmo, icao, national",
        examples=[{"wmo": "10637", "icao": "EDDF"}],
    )
    distance: int | None = Field(
        default=None,
        description="Distance in meters; only when searching around a point",
        examples=[7310],
    )


class StationWithInventory(Station):
    """
    A weather station, optionally with its inventory (MCP only, so the
    HTTP API's schema doesn't include it)
    """

    inventory: list[InventoryRow] | None = Field(
        default=None, description="The station's inventory, if requested"
    )


class StationListMeta(Model):
    """
    Meta data of a station search
    """

    total: int = Field(description="Total number of matches", examples=[1])
    limit: int = Field(examples=[10])
    offset: int = Field(examples=[0])


class StationListResponse(Response):
    """
    Weather stations
    """

    meta: StationListMeta
    data: list[Station]


class StationResponse(Response):
    """
    A weather station
    """

    meta: EmptyMeta
    data: Station


class StationWithInventoryResponse(StationResponse):
    """
    A weather station, optionally with its inventory (MCP only)
    """

    data: StationWithInventory


class InventoryResponse(Response):
    """
    A weather station's inventory
    """

    meta: EmptyMeta
    data: list[InventoryRow]


class _Row(BaseModel):
    """
    Base class of data rows: the nested objects are serialized last
    """

    @model_serializer(mode="wrap")
    def _sources_last(self, handler: SerializerFunctionWrapHandler) -> dict[str, Any]:
        data = handler(self)
        for key in ("normals", "anomalies", "sources"):
            if key in data:
                data[key] = data.pop(key)
        return data


class DataRow(_Row):
    """
    A row of a time series: ``time`` and one key per requested parameter

    With ``sources=true``, ``sources`` names the provider(s) of each value.
    With ``normals=true``, ``normals`` and ``anomalies`` compare the values
    with the climate normals.
    """

    model_config = ConfigDict(
        extra="allow",
        json_schema_extra={
            "additionalProperties": {"type": ["number", "integer", "null"]},
            "examples": [
                {
                    "time": "2024-01-01T12:00:00+00:00",
                    "temp": 3.1,
                    "prcp": 0.2,
                    "sources": {"temp": "metar", "prcp": "dwd_hourly"},
                }
            ],
        },
    )

    time: str | int = Field(
        description="Hourly: ISO 8601 datetime with offset; daily: YYYY-MM-DD; "
        "monthly: YYYY-MM; annual: YYYY; normals: month (1-12)"
    )
    normals: dict[str, float | None] | None = Field(
        default=None,
        description="Climate normal of each value (with normals=true)",
    )
    anomalies: dict[str, float | None] | None = Field(
        default=None,
        description="Difference of each value from its normal (with normals=true)",
    )
    sources: dict[str, str] | None = Field(
        default=None, description="Provider(s) of each value (with sources=true)"
    )


class Period(Model):
    """
    A period of years
    """

    start: int = Field(examples=[1991])
    end: int = Field(examples=[2020])


class TimeSeriesMeta(DataMeta):
    """
    Meta data of time series
    """

    normals_period: Period | None = Field(
        default=None,
        description="Reference period of the climate normals (with normals=true), "
        "null if there are none",
    )


class TimeSeriesResponse(Response):
    """
    A time series
    """

    meta: TimeSeriesMeta
    data: list[DataRow]


class NormalsMeta(DataMeta):
    """
    Meta data of climate normals
    """

    period: Period = Field(description="The reference period used")
    completeness: int = Field(
        description="Share of available monthly values in the period, in percent",
        examples=[99],
    )
    climate: str | None = Field(
        description="Köppen-Geiger climate class (Peel et al., 2007), null "
        "without temperature and precipitation for all months",
        examples=["Cfb"],
    )


class NormalsResponse(Response):
    """
    Climate normals: one row per month
    """

    meta: NormalsMeta
    data: list[DataRow]


class Location(Model):
    """
    The location of point data (coordinates rounded to 3 decimals)
    """

    latitude: float = Field(examples=[50.11])
    longitude: float = Field(examples=[8.68])
    elevation: int | None = Field(description="Meters, if given", examples=[112])


class StationRef(Model):
    """
    A nearby weather station of point data
    """

    id: str = Field(examples=["10637"])
    name: str | None = Field(examples=["Frankfurt Airport"])
    distance: int = Field(description="Distance in meters", examples=[7310])


class PointMeta(TimeSeriesMeta):
    """
    Meta data of point data
    """

    location: Location
    stations: list[StationRef] = Field(
        description="The nearby weather stations interpolated from, closest first"
    )


class PointNormalsMeta(NormalsMeta):
    """
    Meta data of climate normals for a point
    """

    location: Location
    stations: list[StationRef] = Field(
        description="The nearby weather stations interpolated from, closest first"
    )


class PointTimeSeriesResponse(Response):
    """
    A time series for a point
    """

    meta: PointMeta
    data: list[DataRow]


class PointNormalsResponse(Response):
    """
    Climate normals for a point
    """

    meta: PointNormalsMeta
    data: list[DataRow]


class TimeSeriesResult(Response):
    """
    A time series for a weather station or a point
    """

    meta: PointMeta | TimeSeriesMeta
    data: list[DataRow]


class NormalsResult(Response):
    """
    Climate normals for a weather station or a point
    """

    meta: PointNormalsMeta | NormalsMeta
    data: list[DataRow]


class Trend(Model):
    """
    The linear trend of a parameter's annual values
    """

    parameter: str = Field(examples=["temp"])
    start: int = Field(description="First year with data", examples=[1970])
    end: int = Field(description="Last year with data", examples=[2025])
    slope: float = Field(description="Change per decade", examples=[0.45])
    start_value: float = Field(
        description="Value of the trend line in the first year", examples=[9.8]
    )
    end_value: float = Field(
        description="Value of the trend line in the last year", examples=[12.3]
    )
    significant: bool = Field(
        description="Whether the trend is distinguishable from random variations "
        "(95 %, taking autocorrelation into account)"
    )


class TrendsMeta(Model):
    """
    Meta data of trends
    """

    units: dict[str, str] = Field(
        description="Unit of each parameter with a trend", examples=[{"temp": "°C"}]
    )


class TrendsResponse(Response):
    """
    Linear trends of a weather station's annual data
    """

    meta: TrendsMeta
    data: list[Trend]


class ReferenceStationResponse(Response):
    """
    A weather station with a long record
    """

    meta: EmptyMeta
    data: Station | None
