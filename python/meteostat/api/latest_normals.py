"""
Latest Climate Normals

Provides the latest_normals() function for getting the climate normals of the
latest reference period with enough data.
"""

from typing import Callable, Optional

from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Parameter

# WMO standard periods of climate normals, latest first. Monthly data goes
# back to the 18th century, normals before 1881 are left out as very few
# stations have any.
PERIODS = [(start, start + 29) for start in range(1991, 1880, -10)]

# The main climate elements: a period needs at least one of them
MAIN_PARAMETERS = (Parameter.TEMP, Parameter.PRCP)


def latest_normals(
    fetch: Callable[[int, int], Optional[TimeSeries]],
) -> Optional[TimeSeries]:
    """
    Get climate normals of the latest reference period with enough data

    Weather stations which closed or opened within the current reference
    period (1991-2020) often have climate normals of an earlier one. This
    function goes back in steps of ten years until there are normals of
    temperature or precipitation (of any parameter if neither is requested).

    Parameters
    ----------
    fetch : Callable[[int, int], TimeSeries or None]
        Function which returns the climate normals between two years, e.g.
        ``lambda start, end: ms.normals("10637", start, end)``

    Returns
    -------
    TimeSeries or None
        The climate normals (``start`` and ``end`` are the limits of their
        period), or None if there are none for any period since 1881
    """
    for start, end in PERIODS:
        ts = fetch(start, end)
        if ts is not None and _has_normals(ts):
            return ts
    return None


def _has_normals(ts: TimeSeries) -> bool:
    """
    Check if climate normals have values of one of the main parameters
    """
    df = ts.fetch()
    if df is None or df.empty:
        return False
    # Absolute extremes have values even if there are too few years
    columns = [c for c in MAIN_PARAMETERS if c in df.columns] or [
        c for c in df.columns if c not in (Parameter.TXMN, Parameter.TXMX)
    ]
    return bool(df[columns].notna().any(axis=None))
