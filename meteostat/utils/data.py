"""
DataFrame mutations

Meteorological data provided by Meteostat (https://meteostat.net/)
under the terms of the Creative Commons Attribution-NonCommercial
4.0 International Public License.

The code is licensed under the MIT license.
"""

from collections import Counter
from datetime import datetime
from itertools import chain
from typing import Any, List, Optional, Sequence, cast

import numpy as np
import pandas as pd

from meteostat.core.providers import provider_service
from meteostat.enumerations import Frequency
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
        .sort_values(by="source_prio", ascending=False)
        .groupby(["station", "time"])
        .first()  # Prefer value with highest priority
        .drop("source_prio", axis=1)
    )

    # Order columns and return squashed DataFrame
    return df[order_source_columns(df.columns)] if sources else df


def fill_df(
    df: pd.DataFrame, start: datetime, end: datetime, freq: str
) -> pd.DataFrame:
    """
    Fill a DataFrame with a complete date range for each station
    """
    try:
        iterables = [
            df.index.get_level_values("station").unique(),
            pd.date_range(start=start, end=end, freq=freq),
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


def localize_columns(df: pd.DataFrame, timezone: str) -> pd.DataFrame:
    """
    Convert all time columns (``<parameter>_time``, naive UTC) to a time zone
    """
    for column in df.columns:
        if column.endswith("_time"):
            df[column] = df[column].dt.tz_localize("UTC").dt.tz_convert(timezone)
    return df


def observations_to_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate raw observations to hourly records per station and source

    Each observation is assigned to the next full hour (e.g. 08:50 to 09:00,
    09:00 to 09:00). Per hour and source, the latest non-missing value of
    each parameter is used. This matches the hourly aggregation of
    sub-hourly sources (see ``enforce_freq``).
    """
    if df.empty:
        return df

    df = df.reset_index().sort_values("time")
    df["time"] = df["time"].dt.ceil("h")

    return df.groupby(["station", "time", "source"], sort=True).last()


def squash_latest(df: pd.DataFrame, sources: bool = False) -> pd.DataFrame:
    """
    Squash raw observations to the latest value of each parameter per station

    For each parameter, the most recent hour with a value is used (see
    ``observations_to_hourly`` for the assignment to hours). If several
    sources reported a value in that hour, the source with the highest
    priority wins. Among readings of that source, the latest one is used.

    Returns one row per station with the columns ``<parameter>``,
    ``<parameter>_time`` and (optionally) ``<parameter>_source``.
    """
    parameters = list(df.columns)

    # One row per non-missing value
    long = (
        df.melt(var_name="parameter", ignore_index=False)
        .dropna(subset=["value"])
        .reset_index()
    )

    if long.empty:
        return pd.DataFrame(index=pd.Index([], name="station", dtype="object"))

    priorities = {
        source: provider_service.get_source_priority(source)
        for source in long["source"].unique()
    }
    long["hour"] = long["time"].dt.ceil("h")
    long["priority"] = long["source"].map(priorities)

    latest = long.sort_values(
        ["hour", "priority", "time"], ascending=False
    ).drop_duplicates(["station", "parameter"])

    wide = latest.pivot(
        index="station", columns="parameter", values=["value", "time", "source"]
    )

    # Flatten to temp, temp_time, temp_source, rhum, ...
    columns = {}
    for parameter in parameters:
        if parameter not in wide["value"].columns:
            continue
        columns[parameter] = wide["value"][parameter].astype("float64")
        columns[f"{parameter}_time"] = pd.to_datetime(wide["time"][parameter])
        if sources:
            columns[f"{parameter}_source"] = wide["source"][parameter]

    result = pd.DataFrame(columns)
    result.columns.name = None

    return result.sort_index()
