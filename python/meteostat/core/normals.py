"""
Reference Periods of Climate Normals

Finds the latest reference period for which there are climate normals.
"""

from typing import Callable, Optional

import pandas as pd

from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Parameter

# WMO standard periods of climate normals, latest first. Monthly data goes
# back to the 18th century, normals before 1881 are left out as very few
# stations have any.
PERIODS = [(start, start + 29) for start in range(1991, 1880, -10)]

# The main climate elements, which decide whether a period has enough data
MAIN_PARAMETERS = (Parameter.TEMP, Parameter.PRCP)


def find_latest(
    fetch: Callable[[int, int], Optional[TimeSeries]],
) -> Optional[TimeSeries]:
    """
    Get the climate normals of the latest reference period with enough data

    Goes back in steps of ten years until temperature and precipitation have
    normals for all months, as far as they have any (of several stations, one
    is enough). If there's no such period, it's the latest one with some of
    these normals, or with those of any other parameter. None if there are no
    normals since 1881.

    ``fetch`` returns the climate normals between two years.
    """
    partial: Optional[TimeSeries] = None
    other: Optional[TimeSeries] = None
    for start, end in PERIODS:
        ts = fetch(start, end)
        df = ts.fetch() if ts is not None else None
        if df is None or df.empty:
            continue
        counts = [_months(df[c]) for c in MAIN_PARAMETERS if c in df.columns]
        counts = [count for count in counts if not count.empty]
        if counts and all((count == 12).any() for count in counts):
            return ts
        # A station which closed within a period may lack a few months only
        if counts:
            partial = ts if partial is None else partial
        elif df.notna().any(axis=None):
            other = ts if other is None else other
    return other if partial is None else partial


def _months(values: pd.Series) -> pd.Series:
    """
    Number of months with a value, for each station which has any
    """
    values = values.dropna()
    if "station" in values.index.names:
        return values.groupby(level="station").count()
    return pd.Series([len(values)] if len(values) else [], dtype="int64")
