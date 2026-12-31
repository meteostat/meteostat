"""
Nearest Module

Provides the nearest() function for getting data of the nearest weather
stations which have any.
"""

from typing import Callable, List, Optional

import pandas as pd

from meteostat.api.merge import merge
from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Granularity, Parameter

# Number of climate normals of a parameter which covers the whole year
MONTHS = 12


def nearest(
    fetch: Callable[[List[str]], Optional[TimeSeries]],
    stations: pd.DataFrame | List[str],
    limit: int = 10,
) -> Optional[TimeSeries]:
    """
    Get data of the nearest weather stations which have data for a query

    Many stations lack data for a certain period or parameter. This function
    goes through the stations in the given order until ``limit`` of them have
    at least one value. It only loads as many stations as are still missing.
    Climate normals only count if a parameter has them for all months, unless
    there are no such stations. A station's normals of a parameter are left
    out if they are incomplete, but those of another station are not.
    The result can be interpolated using ``ms.interpolate()``.

    Parameters
    ----------
    fetch : Callable[[List[str]], TimeSeries or None]
        Function which returns the time series of a list of station IDs, e.g.
        ``lambda ids: ms.daily(ids, start, end)``
    stations : pd.DataFrame or List[str]
        The candidates, closest first: the result of ``ms.nearby()`` or a list
        of station IDs
    limit : int, optional
        The maximum number of stations with data (default: 10). More than 10
        require ``ms.config.block_large_requests = False``.

    Returns
    -------
    TimeSeries or None
        The time series of the stations which have data (see its ``stations``
        property), or None if there are none
    """
    if not limit >= 1:
        raise ValueError("Limit must be at least 1")

    ids = [
        str(station)
        for station in (
            stations.index if isinstance(stations, pd.DataFrame) else stations
        )
    ]
    series: List[TimeSeries] = []
    # Stations with climate normals for some months only
    partial: List[TimeSeries] = []
    found = 0
    found_partial = 0
    offset = 0

    while found < limit and offset < len(ids):
        batch = ids[offset : offset + limit - found]
        offset += len(batch)
        data = fetch(batch)
        ts = _with_data(data, limit - found)
        if ts is not None:
            series.append(ts)
            found += len(ts.stations)
        elif not series and found_partial < limit:
            rest = _with_data(data, limit - found_partial, complete=False)
            if rest is not None:
                partial.append(rest)
                found_partial += len(rest.stations)

    series = series or partial
    return _drop_incomplete(merge(series)) if series else None


def _count(ts: Optional[TimeSeries]) -> Optional[pd.DataFrame]:
    """
    Number of valid values per station (rows) and parameter (columns)
    """
    # Invalid values are removed by fetch(), so they don't count as data
    df = ts.fetch() if ts is not None else None
    if ts is None or df is None or df.empty:
        return None

    if "station" not in df.index.names:
        # Time series of a single station
        return df.notna().sum().to_frame(ts.stations.index[0]).T

    return df.notna().groupby(level="station").sum()


def _with_data(
    ts: Optional[TimeSeries], limit: int, complete: bool = True
) -> Optional[TimeSeries]:
    """
    Reduce a time series to the first ``limit`` stations which have at least
    one valid value, or complete climate normals if ``complete``
    """
    count = _count(ts)
    if ts is None or ts._df is None or count is None:
        return None

    required = 1
    if ts.granularity is Granularity.NORMALS:
        # Absolute extremes have values even if there are too few years, so
        # they only count if nothing else is requested
        others = count.drop(columns=[Parameter.TXMN, Parameter.TXMX], errors="ignore")
        if not others.columns.empty:
            count = others
        if complete:
            required = MONTHS

    has_data = (count >= required).any(axis=1)
    stations = ts.stations[ts.stations.index.isin(count.index[has_data])].head(limit)
    if stations.empty:
        return None
    if len(stations) == len(ts.stations):
        return ts

    return TimeSeries(
        granularity=ts.granularity,
        stations=stations,
        df=ts._df[ts._df.index.get_level_values("station").isin(stations.index)],
        start=ts.start,
        end=ts.end,
        timezone=ts.timezone,
        multi_station=ts._multi_station,
    )


def _drop_incomplete(ts: TimeSeries) -> TimeSeries:
    """
    Remove a station's climate normals of a parameter if they don't cover all
    months, but those of another station do

    They would distort interpolated normals: the months would come from
    different stations.
    """
    if ts.granularity is not Granularity.NORMALS or len(ts.stations) < 2:
        return ts

    count = _count(ts)
    if ts._df is None or count is None:
        return ts

    complete = count >= MONTHS
    keep = complete | ~complete.any()
    rows = keep.loc[ts._df.index.get_level_values("station"), ts._df.columns]
    ts._df = ts._df.where(rows.to_numpy())
    return ts
