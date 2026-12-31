"""
Shared HTTP query parameters

Values are validated by the core, like MCP tool arguments, so both
interfaces report the same errors. Allowed values are still documented in
the OpenAPI schema.
"""

from typing import Annotated

from fastapi import Path, Query

from meteostat_api.core.catalog import DEFAULT_NORMALS_PERIOD, Units

UnitsQuery = Annotated[
    str | None,
    Query(
        description="Unit system: `metric` (default), `si` or `imperial`",
        json_schema_extra={"enum": [str(u) for u in Units]},
    ),
]

FieldsQuery = Annotated[
    str | None,
    Query(
        description="Comma-separated list of fields to include, e.g. "
        "`id,name,names` (default: all)",
        examples=["id,name,names"],
    ),
]

StationPath = Annotated[
    str,
    Path(description="Meteostat station ID (case-sensitive)", examples=["10637"]),
]

ParametersQuery = Annotated[
    str | None,
    Query(
        description="Comma-separated list of meteorological parameters, e.g. "
        "`temp,prcp` (default: all parameters of the granularity, see "
        "`GET /parameters`)",
        examples=["temp,prcp"],
    ),
]

ModelQuery = Annotated[
    bool | None,
    Query(
        description="Include model data (forecasts and reanalysis): `true` "
        "(default) or `false`"
    ),
]

SourcesQuery = Annotated[
    bool | None,
    Query(
        description="If `true`, each row includes a `sources` object with the "
        "provider(s) of each value"
    ),
]

AnomaliesQuery = Annotated[
    bool | None,
    Query(
        description="If `true`, each row includes the object `anomalies`, the "
        "differences from the climate normals of the latest reference period with "
        "enough data. `meta.normals` has the normals of each month. They don't "
        "include the diurnal cycle: hourly temperatures are usually above normal "
        "in the afternoon and below at night."
    ),
]

TrendsQuery = Annotated[
    bool | None,
    Query(
        description="If `true`, `meta.trends` has the linear trend of each parameter "
        "with at least 30 years of data in the requested period: the change per "
        "decade, the values of the trend line in the first and last year, and "
        "whether the trend is significant."
    ),
]

# Annual data of stations only, but accepted (and rejected) by the others
HiddenTrendsQuery = Annotated[bool | None, Query(include_in_schema=False)]

# Hourly only, but accepted (and rejected) by the other granularities, so
# that HTTP and MCP report the same error
HiddenTimezoneQuery = Annotated[str | None, Query(include_in_schema=False)]

TimezoneQuery = Annotated[
    str | None,
    Query(
        description="IANA time zone of `start`/`end` and of the returned times, "
        "e.g. `Europe/Berlin` (default: `UTC`)",
        examples=["Europe/Berlin"],
    ),
]

LatQuery = Annotated[
    float | None,
    Query(description="Latitude (required)", examples=[50.11]),
]

LonQuery = Annotated[
    float | None,
    Query(description="Longitude (required)", examples=[8.68]),
]

ElevationQuery = Annotated[
    int | None,
    Query(
        description="Elevation in meters (optional). Without it, temperatures "
        "aren't adjusted for height differences (no lapse rate adjustment).",
        examples=[112],
    ),
]

HourlyStart = Annotated[
    str | None,
    Query(
        description="Start: ISO 8601 date or datetime, in `timezone` unless it "
        "has an offset (required)",
        examples=["2024-01-01"],
    ),
]

HourlyEnd = Annotated[
    str | None,
    Query(
        description="End (inclusive): ISO 8601 date or datetime (required); at "
        "most `MS_API_HOURLY_MAX_DAYS` (default 30) days after `start`",
        examples=["2024-01-07"],
    ),
]

DailyStart = Annotated[
    str | None,
    Query(description="Start date: YYYY-MM-DD (required)", examples=["2024-01-01"]),
]

DailyEnd = Annotated[
    str | None,
    Query(
        description="End date (inclusive): YYYY-MM-DD (required); at most "
        "`MS_API_DAILY_MAX_DAYS` (default 3660) days",
        examples=["2024-12-31"],
    ),
]

MonthlyStart = Annotated[
    str | None,
    Query(
        description="Start month: YYYY-MM (optional, default: first available)",
        examples=["2020-01"],
    ),
]

MonthlyEnd = Annotated[
    str | None,
    Query(
        description="End month (inclusive): YYYY-MM (optional, default: last "
        "available)",
        examples=["2024-12"],
    ),
]

AnnualStart = Annotated[
    str | None,
    Query(
        description="Start year: YYYY (optional, default: first available)",
        examples=["1961"],
    ),
]

AnnualEnd = Annotated[
    str | None,
    Query(
        description="End year (inclusive): YYYY (optional, default: last "
        "complete year)",
        examples=["2024"],
    ),
]

NormalsStart = Annotated[
    int | None,
    Query(
        description="Start year (optional, together with `end`; default: the "
        "latest reference period with enough data, "
        f"{DEFAULT_NORMALS_PERIOD[0]}-{DEFAULT_NORMALS_PERIOD[1]} or an earlier one)",
        examples=[1961],
    ),
]

NormalsEnd = Annotated[
    int | None,
    Query(description="End year (inclusive)", examples=[1990]),
]
