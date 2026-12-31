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
    there are no such stations.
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
    offset = 0

    while found < limit and offset < len(ids):
        batch = ids[offset : offset + limit - found]
        offset += len(batch)
        data = fetch(batch)
        ts = _with_data(data)
        if ts is not None:
            series.append(ts)
            found += len(ts.stations)
        elif not series and data is not None:
            rest = _with_data(data, complete=False)
            if rest is not None and sum(len(p.stations) for p in partial) < limit:
                partial.append(rest)

    series = series or partial
    return merge(series) if series else None


def _with_data(ts: Optional[TimeSeries], complete: bool = True) -> Optional[TimeSeries]:
    """
    Reduce a time series to the stations which have at least one valid value,
    and to those with complete climate normals if ``complete``
    """
    if ts is None:
        return None

    # Invalid values are removed by fetch(), so they don't count as data
    df = ts.fetch()
    if ts._df is None or df is None or df.empty:
        return None

    if ts.granularity is Granularity.NORMALS:
        df = _normals(df, complete)
        if df.columns.empty:
            return None

    if "station" not in df.index.names:
        return ts if bool(df.notna().any(axis=None)) else None

    rows = df.notna().any(axis=1)
    with_data = rows[rows].index.get_level_values("station").unique()
    if with_data.empty:
        return None

    return TimeSeries(
        granularity=ts.granularity,
        stations=ts.stations[ts.stations.index.isin(with_data)],
        df=ts._df[ts._df.index.get_level_values("station").isin(with_data)],
        start=ts.start,
        end=ts.end,
        timezone=ts.timezone,
        multi_station=ts._multi_station,
    )


def _normals(df: pd.DataFrame, complete: bool) -> pd.DataFrame:
    """
    Only the climate normals, and if ``complete``, those which cover all months
    of a station

    Stations with normals for some months only would distort interpolated
    normals: the months would come from different stations.
    """
    # Absolute extremes have values even if there are too few years
    df = df.drop(columns=[Parameter.TXMN, Parameter.TXMX], errors="ignore")
    if not complete:
        return df
    if "station" not in df.index.names:
        return df.where(df.notna().sum() == 12)
    return df.where(df.notna().groupby(level="station").transform("sum") == 12)
