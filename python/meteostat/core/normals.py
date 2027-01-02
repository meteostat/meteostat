"""
Reference Periods of Climate Normals

Finds the latest reference period for which there are climate normals.
"""

from typing import Callable, Optional, Sequence

import pandas as pd

from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Parameter

# WMO standard periods of climate normals, latest first. Monthly data goes
# back to the 18th century, normals before 1881 are left out as very few
# stations have any.
PERIODS = [(start, start + 29) for start in range(1991, 1880, -10)]

# The main climate elements, the most important one first
MAIN_PARAMETERS = (Parameter.TEMP, Parameter.PRCP)

# Absolute extremes have a value even if there are too few years
EXTREMES = (Parameter.TXMN, Parameter.TXMX)


def find_latest(
    fetch: Callable[[int, int], Optional[TimeSeries]],
    parameters: Sequence[Parameter | str],
    strict: Optional[Callable[[int, int], Optional[TimeSeries]]] = None,
) -> Optional[TimeSeries]:
    """
    Get the climate normals of the latest reference period with enough data

    Goes back in steps of ten years until there are normals for all months (of
    several stations, one is enough). This is decided by a single parameter,
    as a gap in another one shouldn't lead to much older normals: temperature,
    or precipitation if a period has no temperature normals. If neither is
    requested, it's the first of ``parameters`` with normals, and the absolute
    extremes only if there's nothing else.

    If there's no such period, it's the latest one with some of these normals,
    or with those of any other parameter. None if there are no normals since
    1881.

    ``fetch`` returns the climate normals between two years. ``strict`` does
    the same, but allows fewer missing years: if the latest period lacks one of
    the main elements, it's the latest one with both of them, or else with
    temperature, but none before the period which ``strict`` leads to.
    """
    latest = _find(fetch, parameters)
    if (
        strict is None
        or latest is None
        or not set(MAIN_PARAMETERS) <= set(parameters)
        or _complete(latest, MAIN_PARAMETERS)
    ):
        return latest
    earliest = _find(strict, parameters)
    if earliest is None or earliest.start is None:
        return latest
    periods = [
        fetch(start, end) for start, end in PERIODS if start >= earliest.start.year
    ]
    for elements in (MAIN_PARAMETERS, MAIN_PARAMETERS[:1]):
        for ts in periods:
            if _complete(ts, elements):
                return ts
    return latest


def _find(
    fetch: Callable[[int, int], Optional[TimeSeries]],
    parameters: Sequence[Parameter | str],
) -> Optional[TimeSeries]:
    """
    The latest period with enough data, or else with some of it
    """
    deciding = (
        [p for p in MAIN_PARAMETERS if p in parameters]
        or [p for p in parameters if p not in EXTREMES]
        or list(parameters)
    )
    partial: Optional[TimeSeries] = None
    other: Optional[TimeSeries] = None
    for start, end in PERIODS:
        ts = fetch(start, end)
        df = ts.fetch() if ts is not None else None
        if df is None or df.empty:
            continue
        months = next(
            (m for p in deciding if p in df.columns and (m := _months(df[p]))), 0
        )
        if months == 12:
            return ts
        # A station which closed within a period may lack a few months only
        if months:
            partial = ts if partial is None else partial
        elif df.notna().any(axis=None):
            other = ts if other is None else other
    return other if partial is None else partial


def _complete(ts: Optional[TimeSeries], parameters: Sequence[Parameter]) -> bool:
    """
    Whether a station has normals of all these parameters for all months
    """
    df = ts.fetch() if ts is not None else None
    if df is None or not set(parameters) <= set(df.columns):
        return False
    return _months(df[list(parameters)].dropna()[parameters[0]]) == 12


def _months(values: pd.Series) -> int:
    """
    Number of months with a value, of the station with the most
    """
    values = values.dropna()
    if "station" in values.index.names and not values.empty:
        return int(values.groupby(level="station").count().max())
    return len(values)
