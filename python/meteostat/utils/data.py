"""
DataFrame mutations

Meteorological data provided by Meteostat (https://meteostat.net/)
under the terms of the Creative Commons Attribution-NonCommercial
4.0 International Public License.

The code is licensed under the MIT license.
"""

from collections import Counter
from datetime import datetime, time, timedelta
from itertools import chain
from typing import Any, List, Optional, Sequence, cast

import numpy as np
import pandas as pd

from meteostat.core.providers import provider_service
from meteostat.enumerations import Frequency, Granularity
from meteostat.typing import Station


def safe_concat(
    frames: Sequence[Optional[pd.DataFrame]], axis: int = 0, **kwargs: Any
) -> Optional[pd.DataFrame]:
    """
    Filter out None values from a list of DataFrames and concatenate the rest.

    Returns None if no valid frames remain.
    """
    valid = [df for df in frames if df is not None]
    if not valid:
        return None
    # Cast is safe: concatenating DataFrames always returns a DataFrame
    return cast(pd.DataFrame, pd.concat(valid, axis=axis, **kwargs))


def parse_station_ids(station: Optional[str | List[str]]) -> Optional[List[str]]:
    """
    Parse one or more station IDs into a list (None for all stations)
    """
    if station is None:
        return None
    return [station] if isinstance(station, str) else list(station)


def filter_index(
    df: pd.DataFrame, level: str, values: Optional[Sequence[str]]
) -> pd.DataFrame:
    """
    Keep the rows whose index level is one of the given values

    Returns the DataFrame unchanged if values is None.
    """
    if values is None:
        return df
    return df.loc[df.index.get_level_values(level).isin([str(v) for v in values])]


def stations_to_df(stations: List[Station]) -> pd.DataFrame:
    """
    Convert list of stations to DataFrame
    """
    assert len(stations) > 0 and all(
        isinstance(station, Station) for station in stations
    )

    return pd.DataFrame.from_records(
        [
            {
                "id": station.id,
                "name": station.name,
                "country": station.country,
                "latitude": station.latitude,
                "longitude": station.longitude,
                "elevation": station.elevation,
                "timezone": station.timezone,
            }
            for station in stations
        ],
        index="id",
    )


def squash_df(df: pd.DataFrame, sources: bool = False) -> pd.DataFrame:
    """
    Squash a DataFrame based on the source priority
    """
    # Capture the columns
    columns = df.columns

    # Add source priority column
    df["source_prio"] = df.index.get_level_values("source").map(
        provider_service.get_source_priority
    )

    # Shift source information to columns
    if sources:
        df = df.reset_index(level="source")
        for column in columns:
            df[f"{column}_source"] = np.where(df[column].notna(), df["source"], np.nan)
        df = df.set_index("source", append=True)

    # Get highest priority value/source for each station and time
    df = (
        df.groupby(level=["station", "time", "source"])
        .last()  # In case of duplicate index, the last row will be prefered
        .sort_values(by="source_prio", ascending=False, kind="stable")
        .groupby(["station", "time"])
        .first()  # Prefer value with highest priority
        .drop("source_prio", axis=1)
    )

    # Order columns and return squashed DataFrame
    return df[order_source_columns(df.columns)] if sources else df


def count_times(start: datetime, end: datetime, granularity: Granularity) -> int:
    """
    Count the timestamps of a complete time series between two dates (inclusive)

    This is calculated without a date range, because pandas 2 can't represent
    dates before 1677 or after 2262, which may be used to get all data.
    """
    # Plain datetime objects support all years, pd.Timestamp may not
    start, end = (datetime.combine(d.date(), d.time()) for d in (start, end))
    midnight = datetime.combine(start.date(), time())

    if granularity in (Granularity.MONTHLY, Granularity.ANNUAL):
        months = 1 if granularity is Granularity.MONTHLY else 12
        first = start.year * 12 + start.month - 1
        last = (end.year * 12 + end.month - 1) // months
        # Round up if the start is after the beginning of its month
        if start > midnight.replace(day=1):
            first += 1
        first = -(-first // months)
    else:
        hourly = granularity is Granularity.HOURLY
        step = timedelta(hours=1) if hourly else timedelta(days=1)
        first = -((datetime.min - start) // step)
        last = (end - datetime.min) // step

    return max(last - first + 1, 0)


def fill_df(
    df: pd.DataFrame, start: datetime, end: datetime, freq: str
) -> pd.DataFrame:
    """
    Fill a DataFrame with a complete date range for each station
    """
    # Rows sit on full hours, days or months, but the start may lie in between
    # (e.g. midnight in India is 18:30 UTC): count from midnight, so that the
    # range matches the existing rows
    start = pd.Timestamp(start)
    times = pd.date_range(start=start.normalize(), end=end, freq=freq)

    try:
        iterables = [
            df.index.get_level_values("station").unique(),
            times[times >= start],
        ]
        names = ["station", "time"]
        if "source" in df.index.names:
            iterables.append(df.index.get_level_values("source").unique())
            names.append("source")
        # Create a new MultiIndex with every hour for each station
        new_index = pd.MultiIndex.from_product(iterables, names=names)

        # Reindex the DataFrame to add missing rows
        df = df.reindex(index=new_index)
        return df
    except KeyError:
        return df


def localize(df: pd.DataFrame, timezone: str) -> pd.DataFrame:
    """
    Convert time data to any time zone.

    Handles both timezone-naive (assumes UTC) and timezone-aware data.
    """
    time_index = df.index.get_level_values("time")

    # Check if already tz-aware
    if hasattr(time_index, "tz") and time_index.tz is not None:
        # Already aware - just convert
        return df.tz_convert(timezone, level="time")
    else:
        # Naive - localize first, then convert
        return df.tz_localize("UTC", level="time").tz_convert(timezone, level="time")


def reshape_by_source(df: pd.DataFrame) -> pd.DataFrame:
    """
    Reshape a DataFrame so that the source columns are pivoted into
    their own level of the index
    """
    # Extract value rows and source rows
    value_rows = df.loc[:, ~df.columns.str.endswith("_source")]
    source_rows = df.loc[:, df.columns.str.endswith("_source")]

    # Melt both value_rows and source_rows
    value_melted = value_rows.reset_index().melt(id_vars="time")
    source_melted = source_rows.reset_index().melt(id_vars="time")

    # Remove '_source' from the variable names in source_melted
    source_melted["variable"] = source_melted["variable"].str.replace("_source", "")

    # Merge the melted DataFrames
    merged_df = pd.merge(
        value_melted, source_melted, on=["time", "variable"], suffixes=("", "_source")
    )

    # Drop rows with missing values
    merged_df = merged_df.dropna(subset=["value"])

    # Pivot the DataFrame
    df_pivoted = merged_df.pivot(
        index=["time", "value_source"], columns="variable", values="value"
    )

    # Flatten the MultiIndex
    df_pivoted.index = df_pivoted.index.rename(["time", "source"])
    df_pivoted.columns.name = None

    # Preserve the original parameter column order from value_rows
    # Pivot often produces alphabetical column order; reindex to match input
    ordered_columns = [col for col in value_rows.columns if col in df_pivoted.columns]
    if ordered_columns:
        df_pivoted = df_pivoted.reindex(columns=ordered_columns)

    return df_pivoted


def aggregate_sources(series: pd.Series) -> str:
    """
    Concatenate multiple data sources into a unique source string,
    ordered by the number of occurrences.
    """
    # Extract sources and flatten them
    sources = [str(item) for item in series if pd.notna(item)]
    flat_sources = list(chain(*[source.split() for source in sources]))

    # Count occurrences of each source
    source_counts = Counter(flat_sources)

    # Sort sources by count in descending order
    sorted_sources = sorted(source_counts, key=lambda s: source_counts[s], reverse=True)

    # Concatenate sorted sources into a unique source string
    return " ".join(sorted_sources)


def aggregate_sources_by(df: pd.DataFrame, by: Any, columns: list) -> pd.DataFrame:
    """
    Aggregate source columns per group, like
    ``df.groupby(by)[columns].agg(aggregate_sources)``, but in a single pass
    over the rows instead of one pandas call per group and column
    """
    grouped = df.groupby(by)
    codes = grouped.ngroup().to_numpy()
    index = grouped.size().index
    result = {}
    for col in columns:
        counters: list[Counter] = [Counter() for _ in range(len(index))]
        for code, value in zip(codes, df[col].to_numpy()):
            # Rows with a missing group key belong to no group
            if code >= 0 and pd.notna(value):
                counters[code].update(str(value).split())
        # Sorted by count in descending order, ties in order of appearance
        # (as in aggregate_sources())
        result[col] = [
            " ".join(sorted(counter, key=counter.__getitem__, reverse=True))
            for counter in counters
        ]
    return pd.DataFrame(result, index=index, columns=pd.Index(columns))


def enforce_freq(df: pd.DataFrame, freq: Frequency) -> pd.DataFrame:
    """
    Enforce a specific frequency on a DataFrame by resampling

    Sources like GHCNh/METAR report sub-interval observations where
    different parameters (e.g. pressure vs. wind) are only populated at
    different timestamps within the same hour. Binning with
    closed="right", label="right" and taking the last non-null value per
    column picks the reading closest to (and not after) the labeled
    timestamp, matching standard hourly reporting conventions, instead of
    an arbitrary early reading from later in the hour.
    """
    df.index = pd.to_datetime(df.index.get_level_values("time"))
    return df.resample(freq, closed="right", label="right").last()


def order_source_columns(columns: pd.Index) -> List[str]:
    """
    Order source columns
    """
    ordered_columns = []

    for col in columns:
        if not col.endswith("_source"):
            ordered_columns.append(col)
            ordered_columns.append(f"{col}_source")

    return ordered_columns
