"""
Nearby Module

Provides the nearby() function for finding weather stations close to a
geographical point, based on the Meteostat stations Parquet file.
"""

from typing import Optional

import numpy as np
import pandas as pd

from meteostat.api.point import Point
from meteostat.api.stations import stations

EARTH_RADIUS = 6371000  # Mean earth radius in meters

COLUMNS = [
    "name",
    "country",
    "region",
    "latitude",
    "longitude",
    "elevation",
    "timezone",
]


def nearby(
    point: Point,
    radius: int = 50000,
    limit: int = 100,
    cache: bool = True,
    user_agent: Optional[str] = None,
) -> pd.DataFrame:
    """
    Get weather stations ordered by distance to a point

    Parameters
    ----------
    point : Point
        The geographical point to search around
    radius : int
        The maximum distance in meters (default: 50000)
    limit : int
        The maximum number of stations to return (default: 100)
    cache : bool, optional
        Use the local cache for this call. Defaults to True. The cache is
        never used if ``config.cache_enable`` is False.
    user_agent : str, optional
        User-Agent sent with this call's HTTP requests to identify your
        application. Defaults to ``config.user_agent``.

    Returns
    -------
    pd.DataFrame
        Stations indexed by ID, including a ``distance`` column (meters)
    """
    df = stations(COLUMNS, cache=cache, user_agent=user_agent)

    lat1 = np.radians(point.latitude)
    lon1 = np.radians(point.longitude)
    lat2 = np.radians(df["latitude"].to_numpy(dtype="float64"))
    lon2 = np.radians(df["longitude"].to_numpy(dtype="float64"))

    # Haversine formula
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    distance = 2 * EARTH_RADIUS * np.arcsin(np.sqrt(np.clip(a, 0, 1)))

    result = df.assign(distance=np.round(distance, 1))
    result = result[result["distance"] <= radius]
    result = result.sort_values("distance", kind="stable").head(limit)

    return result
