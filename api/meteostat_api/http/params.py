"""
Shared HTTP query parameters

Values are validated by the core, like MCP tool arguments, so both
interfaces report the same errors. Allowed values are still documented in
the OpenAPI schema.
"""

from typing import Annotated

from fastapi import Path, Query

from meteostat_api.core.catalog import Units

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
        "`id,name,names` (`names`, the names in all languages, are only "
        "included when requested here)",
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

TimezoneQuery = Annotated[
    str | None,
    Query(
        description="IANA time zone of `start`/`end` and of the returned times, "
        "e.g. `Europe/Berlin` (default: `UTC`)",
        examples=["Europe/Berlin"],
    ),
]
