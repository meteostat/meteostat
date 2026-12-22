"""
Point Class

A geographical point used for querying nearby weather stations and spatial interpolation.
"""

from typing import Optional


class Point:
    """
    A geographical point
    """

    latitude: float
    longitude: float
    elevation: Optional[int]

    def __init__(
        self, latitude: float, longitude: float, elevation: Optional[int] = None
    ) -> None:
        # Chained comparisons also reject NaN, which would otherwise pass
        # both bounds checks and silently yield NaN distances downstream
        if not -90 <= latitude <= 90:
            raise ValueError("Latitude must be between -90 and 90")

        if not -180 <= longitude <= 180:
            raise ValueError("Longitude must be between -180 and 180")

        self.latitude = latitude
        self.longitude = longitude
        self.elevation = elevation
