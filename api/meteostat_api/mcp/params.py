"""
Shared MCP tool arguments

Values are validated by the core, like HTTP query parameters, so both
interfaces report the same errors. Allowed values are still part of the
input schema. Descriptions are written for LLMs.
"""

from typing import Annotated

from pydantic import Field

from meteostat_api.core.catalog import CALCULATED, Granularity, allowed_parameters
from meteostat_api.core.catalog import Units as UnitSystem

Units = Annotated[
    str,
    Field(
        description="Unit system: metric (°C, mm, km/h), si (K, mm, m/s) or "
        "imperial (°F, in, mph)",
        json_schema_extra={"enum": [str(u) for u in UnitSystem]},
    ),
]


def parameters(*granularities: Granularity) -> object:
    """
    The ``parameters`` argument of a tool, listing the allowed values of
    its granularities
    """
    allowed = "; ".join(
        f"{granularity}: {', '.join(allowed_parameters(granularity))}"
        for granularity in granularities
    )
    calculated = [p for g in granularities for p in CALCULATED.get(g, [])]
    default = f"all except {', '.join(calculated)}" if calculated else "all"
    return Annotated[
        list[str] | None,
        Field(
            description="Meteorological parameters, e.g. ['temp', 'prcp'] "
            f"(default: {default}). Allowed: {allowed}. coco is a weather condition "
            "code; see list_parameters for names, units and code labels."
        ),
    ]


Model = Annotated[
    bool,
    Field(
        description="Include model data (forecasts, reanalysis), which fills "
        "gaps in the observations and covers recent and future days. Set to "
        "false for observations only."
    ),
]

Sources = Annotated[
    bool,
    Field(
        description="Add a `sources` object to each row with the provider(s) of "
        "each value (see list_providers for their data quality grade)"
    ),
]

Anomalies = Annotated[
    bool,
    Field(
        description="Add the object `anomalies` to each row, the differences from "
        "the climate normals (`meta.normals`, January to December), e.g. to tell "
        "whether a month was unusually warm or wet. Not suited for single hours, "
        "as the normals don't include the diurnal cycle"
    ),
]

Trends = Annotated[
    bool,
    Field(
        description="Annual data of a station only: add `meta.trends`, the linear "
        "trend of each parameter with at least 30 years of data in the period "
        "(change per decade, values of the trend line in the first and last year, "
        "statistical significance)"
    ),
]

HourlyTimezone = Annotated[
    str | None,
    Field(
        description="Hourly data only: IANA time zone of start/end and of the "
        "returned times, e.g. 'Europe/Berlin' (default: UTC)"
    ),
]

StationFields = Annotated[
    list[str] | None,
    Field(
        description="Fields to include (default: all). Allowed: "
        "id, name, names (non-English names), country, region, latitude, "
        "longitude, elevation, timezone, identifiers, distance (only with "
        "lat/lon)"
    ),
]

Fields = Annotated[
    list[str] | None,
    Field(
        description="Fields to include (default: all). Allowed: "
        "id, name, names (non-English names), country, region, latitude, "
        "longitude, elevation, timezone, identifiers"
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
        description="Latitude of a location, instead of station. The data is "
        "interpolated from nearby weather stations."
    ),
]

Lon = Annotated[float | None, Field(description="Longitude of the location")]

Elevation = Annotated[
    int | None,
    Field(
        description="Elevation of the location in meters (optional). Adjusts "
        "interpolated temperatures for height differences, e.g. in mountains."
    ),
]
