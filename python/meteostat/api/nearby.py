"""
Nearby Module

Provides the nearby() function for finding weather stations close to a
geographical point, based on the Meteostat stations Parquet file.
"""

import numpy as np
import pandas as pd

from meteostat.api.point import Point
from meteostat.api.stations import stations

EARTH_RADIUS = 6371000  # Mean earth radius in meters


def nearby(
    point: Point,
    radius: int = 50000,
    limit: int = 100,
    elevation_weight: float = 0,
) -> pd.DataFrame:
    """
    Get weather stations ordered by distance to a point

    With an ``elevation_weight``, stations at a similar elevation as the point
    come first. The data of such stations is often more representative of the
    point, especially in the mountains.

    Parameters
    ----------
    point : Point
        The geographical point to search around
    radius : int
        The maximum distance in meters (default: 50000)
    limit : int
        The maximum number of stations to return (default: 100)
    elevation_weight : float
        Weight of the elevation difference in the order of the stations
        (default: 0, i.e. by distance only), like in ``ms.interpolate()``: with
        300, 100 m of elevation difference count like 30 km. Requires a point
        with an elevation, otherwise it has no effect. The radius and the
        ``distance`` column aren't affected.

    Returns
    -------
    pd.DataFrame
        Stations indexed by ID, with the same columns as ``ms.stations()``
        plus a ``distance`` column (meters)
    """
    # Reject negative values instead of letting them reach the filters
    # below: a negative limit would make DataFrame.head() drop stations
    # from the end of the result, and a negative or NaN radius would
    # silently match nothing. The negated comparison also rejects NaN.
    if not radius >= 0:
        raise ValueError("Radius must not be negative")

    if not limit >= 0:
        raise ValueError("Limit must not be negative")

    if not elevation_weight >= 0:
        raise ValueError("Elevation weight must not be negative")

    df = stations()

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
    result = result.sort_values("distance", kind="stable")

    if elevation_weight and point.elevation is not None:
        difference = result["elevation"].astype("float64") - point.elevation
        # Stations at the point come first, and those without an elevation last
        order = np.hypot(result["distance"], difference * elevation_weight)
        order = order.where(result["distance"] > 0, 0)
        result = result.loc[order.sort_values(kind="stable").index]

    return result.head(limit)
