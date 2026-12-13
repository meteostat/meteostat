"""
Shared HTTP query parameters

Values are validated by the core, like MCP tool arguments, so both
interfaces report the same errors. Allowed values are still documented in
the OpenAPI schema.
"""

from typing import Annotated

from fastapi import Query

from meteostat_api.core.catalog import Units

UnitsQuery = Annotated[
    str | None,
    Query(
        description="Unit system: `metric` (default), `si` or `imperial`",
        json_schema_extra={"enum": [str(u) for u in Units]},
    ),
]
