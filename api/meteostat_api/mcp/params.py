"""
Shared MCP tool arguments

Values are validated by the core, like HTTP query parameters, so both
interfaces report the same errors. Allowed values are still part of the
input schema.
"""

from typing import Annotated

from pydantic import Field

from meteostat_api.core.catalog import PARAMETERS
from meteostat_api.core.catalog import Units as UnitSystem

Units = Annotated[
    str,
    Field(
        description="Unit system: metric (°C, mm, km/h), si (K, mm, m/s) or "
        "imperial (°F, in, mph)",
        json_schema_extra={"enum": [str(u) for u in UnitSystem]},
    ),
]

Fields = Annotated[
    list[str] | None,
    Field(
        description="Station fields to include (default: all except names). "
        "Allowed: id, name, names (names in all languages), country, region, "
        "latitude, longitude, elevation, timezone, identifiers, distance"
    ),
]

StationId = Annotated[
    str,
    Field(
        description="Meteostat station ID (case-sensitive), e.g. '10637' "
        "(Frankfurt Airport). "
        "Use find_stations to look it up by name, WMO/ICAO ID or location."
    ),
]

_ALLOWED = "; ".join(
    f"{granularity}: {', '.join(parameters)}"
    for granularity, parameters in PARAMETERS.items()
)

Parameters = Annotated[
    list[str] | None,
    Field(
        description="Meteorological parameters, e.g. ['temp', 'prcp'] (default: "
        f"all of the granularity). Allowed: {_ALLOWED}. See list_parameters for "
        "names and units."
    ),
]

Model = Annotated[
    bool,
    Field(
        description="Include model data (forecasts, reanalysis) where "
        "observations are missing"
    ),
]

Sources = Annotated[
    bool,
    Field(
        description="Add a `sources` object to each row with the provider of each value"
    ),
]

Timezone = Annotated[
    str | None,
    Field(
        description="Hourly only: IANA time zone of start/end and of the "
        "returned times, e.g. 'Europe/Berlin' (default: UTC)"
    ),
]

OptionalStationId = Annotated[
    str | None,
    Field(
        description="Meteostat station ID, e.g. '10637' (Frankfurt Airport); use "
        "find_stations to look it up. Alternatively, give lat/lon for any "
        "location."
    ),
]

Lat = Annotated[
    float | None,
    Field(
        description="Latitude of a location, instead of station; data is "
        "computed from nearby weather stations"
    ),
]

Lon = Annotated[float | None, Field(description="Longitude of a location")]

Elevation = Annotated[
    int | None,
    Field(
        description="Elevation of the location in meters (optional, improves "
        "temperatures in hilly terrain)"
    ),
]
