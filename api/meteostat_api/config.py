"""
Settings

The Meteostat API is configured through environment variables with the
prefix ``MS_API_``, e.g. ``MS_API_HOURLY_MAX_DAYS=60``. The Meteostat Python
library reads its own ``MS_`` variables (e.g. ``MS_CACHE_DIRECTORY``).
"""

import math
import os
from collections.abc import Mapping
from dataclasses import dataclass, fields
from typing import Any, Self

import meteostat as ms

PREFIX = "MS_API_"

# The library blocks requests for more stations, unless its
# ``block_large_requests`` setting is disabled
MAX_STATIONS_PER_REQUEST = 10

_TRUE = {"1", "true", "yes", "on"}
_FALSE = {"0", "false", "no", "off"}


def _parse(name: str, value: str, kind: type) -> Any:
    """
    Parse the value of an environment variable
    """
    value = value.strip()
    if kind is bool:
        if value.lower() in _TRUE:
            return True
        if value.lower() in _FALSE:
            return False
        raise ValueError(f"{PREFIX}{name.upper()} must be true or false")
    try:
        return kind(value)
    except ValueError:
        raise ValueError(
            f"{PREFIX}{name.upper()} must be a number, got '{value}'"
        ) from None


@dataclass(frozen=True)
class Settings:
    """
    Meteostat API settings
    """

    # Maximum date range of hourly data in days
    hourly_max_days: int = 30
    # Maximum date range of daily data in days (ten years with leap days)
    daily_max_days: int = 3660
    # Minimum length of climate normals periods in years
    normals_min_years: int = 10
    # Search radius for the stations of point data in meters
    point_radius: int = 50000
    # Number of stations used for point data: the nearest ones within the
    # radius that have data for the request
    point_stations: int = 5
    # Maximum number of stations within the radius, nearest first, checked
    # for data (limits the work for areas with many stations without data)
    point_candidates: int = 20
    # Interpolation: maximum distance (m) and elevation difference (m) for
    # using the nearest station's values directly
    point_distance_threshold: int = 5000
    point_elevation_threshold: int = 50
    # Interpolation: weight of the elevation difference in the effective
    # distance, and power of the inverse distance weighting
    point_elevation_weight: float = 10.0
    point_power: float = 2.0
    # Interpolation: lapse rate (°C per 1000 m) and the minimum elevation
    # difference (m) at which temperatures are adjusted
    point_lapse_rate: float = 6.5
    point_lapse_rate_threshold: int = 50
    # Serve the MCP server at /mcp
    mcp: bool = True

    def __post_init__(self) -> None:
        for field in fields(self):
            value = getattr(self, field.name)
            if field.type is float and not math.isfinite(value):
                raise ValueError(
                    f"{PREFIX}{field.name.upper()} must be a finite number"
                )
            if field.type in (int, float) and value < 0:
                raise ValueError(f"{PREFIX}{field.name.upper()} must not be negative")
        for name in (
            "hourly_max_days",
            "daily_max_days",
            "point_stations",
            "point_candidates",
        ):
            if getattr(self, name) < 1:
                raise ValueError(f"{PREFIX}{name.upper()} must be at least 1")
        if (
            self.point_stations > MAX_STATIONS_PER_REQUEST
            and ms.config.block_large_requests
        ):
            raise ValueError(
                f"{PREFIX}POINT_STATIONS must be at most {MAX_STATIONS_PER_REQUEST}, "
                "unless MS_BLOCK_LARGE_REQUESTS is false"
            )

    @classmethod
    def from_env(cls, environ: Mapping[str, str] | None = None) -> Self:
        """
        Read settings from ``MS_API_*`` environment variables
        """
        environ = os.environ if environ is None else environ
        values: dict[str, Any] = {}
        for field in fields(cls):
            raw = environ.get(f"{PREFIX}{field.name.upper()}")
            if raw is not None and raw.strip() != "":
                values[field.name] = _parse(field.name, raw, field.type)  # type: ignore[arg-type]
        return cls(**values)
