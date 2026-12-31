"""
Reference Station

Provides the reference_station() function for finding a weather station with a
long record near a location.
"""

from datetime import datetime
from typing import Optional

import pandas as pd

from meteostat.api.annual import annual
from meteostat.api.inventory import inventory
from meteostat.api.nearby import nearby
from meteostat.api.point import Point
from meteostat.api.station import station
from meteostat.core.providers import MODEL_GRADES, provider_service
from meteostat.enumerations import Parameter
from meteostat.typing import Station

# How many stations are compared
CANDIDATES = 10
# Years needed for trends, counted from 1900
MIN_YEARS = 30
FIRST_YEAR = 1900
# Longer records aren't better: a closer station is worth more by then
MAX_YEARS = 80
# Years needed within the current reference period (80 %), for anomalies
REFERENCE_PERIOD = (1991, 2020)
MIN_REFERENCE_YEARS = 24
# A station much higher or lower than the location has another climate (meters)
MAX_ELEVATION_DIFFERENCE = 500
# 100 m of elevation difference count as 10 km
ELEVATION_WEIGHT = 100
# A station which is this much closer (meters) makes up for a year of data
DISTANCE_PER_YEAR = 2000


def reference_station(
    point: Point, radius: int = 100000, exclude: Optional[str] = None
) -> Optional[Station]:
    """
    Find a weather station with a long record for comparisons over time

    Interpolated data is accurate for a day or an average, but which stations
    contribute to it changes over the decades. In a long series, such changes
    look like warming or cooling. Trends, records and other comparisons over
    time should therefore use the data of a single weather station.

    The station has at least 30 years of measured temperatures, covers the
    current reference period (1991-2020) and is still active. Its elevation
    differs by at most 500 m from the point's. Of several stations, those with
    a longer record are preferred, up to 80 years. Distance counts as well:
    2 km make up for a year of data.

    Parameters
    ----------
    point : Point
        The location, ideally with an elevation
    radius : int, optional
        The maximum distance in meters (default: 100000)
    exclude : str, optional
        ID of a station which isn't an option, e.g. to find an alternative for
        a station with a short record

    Returns
    -------
    Station or None
        The weather station, or None if there's none
    """
    candidates = _candidates(point, radius, exclude)
    if candidates.empty:
        return None

    df = annual(
        list(candidates.index), FIRST_YEAR, parameters=[Parameter.TEMP], model=False
    ).fetch()
    if df is None:
        return None

    active_since = _active_since()
    first, last = REFERENCE_PERIOD
    best: Optional[str] = None
    best_score = float("-inf")
    for station_id, distance in candidates["effective_distance"].items():
        if station_id not in df.index.get_level_values("station"):
            continue
        values = df.xs(station_id, level="station")[Parameter.TEMP].dropna()
        years = pd.DatetimeIndex(values.index).year.to_numpy()
        if (
            len(years) < MIN_YEARS
            or years.max() < active_since
            or ((years >= first) & (years <= last)).sum() < MIN_REFERENCE_YEARS
        ):
            continue
        score = min(len(years), MAX_YEARS) - distance / DISTANCE_PER_YEAR
        if score > best_score:
            best, best_score = str(station_id), score

    return station(best) if best is not None else None


def _active_since() -> int:
    """
    Active stations have data for one of the last two years
    """
    return datetime.now().year - 2


def _candidates(point: Point, radius: int, exclude: Optional[str]) -> pd.DataFrame:
    """
    Nearby stations which still measure temperatures, closest first
    """
    df = nearby(point, radius=radius, limit=1000)
    df = df[df.index != exclude]
    distance = df["distance"].astype("float64")

    if point.elevation is not None:
        difference = (df["elevation"].astype("float64") - point.elevation).abs()
        distance = distance + difference.fillna(0) * ELEVATION_WEIGHT
        distance = distance[~(difference > MAX_ELEVATION_DIFFERENCE)]
        df = df.loc[distance.index]

    df = df.assign(effective_distance=distance)
    df = df[df.index.isin(_measuring(list(df.index)))]
    return df.sort_values("effective_distance", kind="stable").head(CANDIDATES)


def _measuring(station_ids: list[str]) -> set[str]:
    """
    Stations with recent temperature measurements according to the inventory
    """
    df = inventory(station_ids).df if station_ids else None
    if df is None or df.empty:
        return set()

    measured = [
        provider
        for provider in df.index.get_level_values("provider").unique()
        if (spec := provider_service.get_provider(provider)) is not None
        and spec.grade is not None
        and spec.grade not in MODEL_GRADES
    ]
    # Daily means may be based on the minimum and maximum
    parameters = [Parameter.TEMP, Parameter.TMIN, Parameter.TMAX]
    df = df[
        df.index.get_level_values("provider").isin(measured)
        & df.index.get_level_values("parameter").isin(parameters)
        & (df["end"] >= pd.Timestamp(_active_since(), 1, 1))
    ]
    return set(df.index.get_level_values("station"))
