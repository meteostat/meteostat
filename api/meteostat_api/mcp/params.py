"""
Shared MCP tool arguments

Values are validated by the core, like HTTP query parameters, so both
interfaces report the same errors. Allowed values are still part of the
input schema.
"""

from typing import Annotated

from pydantic import Field

from meteostat_api.core.catalog import Units as UnitSystem

Units = Annotated[
    str,
    Field(
        description="Unit system: metric (°C, mm, km/h), si (K, mm, m/s) or "
        "imperial (°F, in, mph)",
        json_schema_extra={"enum": [str(u) for u in UnitSystem]},
    ),
]
