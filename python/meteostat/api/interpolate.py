"""
Interpolation Module

Provides spatial interpolation functions for meteorological data.
"""

import warnings
from enum import Enum
from typing import Optional, Union

import numpy as np
import pandas as pd

from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries
from meteostat.typing import Station
from meteostat.enumerations import Parameter
from meteostat.interpolation.lapserate import apply_lapse_rate
from meteostat.interpolation.nearest import nearest_neighbor
from meteostat.interpolation.adw import angular_distance_weighting
from meteostat.utils.conversions import temp_rhum_to_dwpt
from meteostat.utils.data import (
    aggregate_sources_by,
    reshape_by_source,
    stations_to_df,
)
from meteostat.utils.geo import get_distance
from meteostat.utils.parsers import parse_station
from meteostat.core.schema import schema_service
from meteostat.core.logger import logger


# Parameters that are categorical and should not use ADW interpolation
CATEGORICAL_PARAMETERS = {Parameter.CLDC, Parameter.COCO}

# Directions, which ADW averages as vectors
CIRCULAR_PARAMETERS = [Parameter.WDIR]

# Amounts that are often zero, which ADW interpolates conditionally: first
# whether there is any, then how much
CONDITIONAL_PARAMETERS = [Parameter.PRCP, Parameter.SNWD]

# Wind directions are averaged as wind vectors, with the wind speed as their
# length: calm is often reported as 0°, which would pull them to north
VECTOR_LENGTHS = {Parameter.WDIR: Parameter.WSPD}

# Location-related columns added during interpolation that aren't part of
# the weather data schema and must be excluded from it
LOCATION_COLUMNS = [
    "latitude",
    "longitude",
    "elevation",
    "distance",
    "effective_distance",
    "elevation_diff",
]


def _create_timeseries(
    ts: TimeSeries, point: Point, df: Optional[pd.DataFrame] = None
) -> TimeSeries:
    """
    Create a TimeSeries object from interpolated DataFrame
    """
    parsed = parse_station(point)
    stations_list = [parsed] if isinstance(parsed, Station) else parsed

    # Convert stations to DataFrame
    stations_df = stations_to_df(stations_list)

    return TimeSeries(
        ts.granularity,
        stations_df,
        df=df,
        start=ts.start,
        end=ts.end,
        timezone=ts.timezone,
    )


def _add_source_columns(
    result: pd.DataFrame,
    df: pd.DataFrame,
) -> pd.DataFrame:
    """
    Add source columns to the result DataFrame
    """
    source_cols = [c for c in df.columns if c.endswith("_source")]
    if source_cols:
        grouped = aggregate_sources_by(df, "time", source_cols)
        grouped.index.name = "time"

        # Safely align on time and add/fill source columns without causing overlaps
        result_has_time_col = "time" in result.columns
        if result_has_time_col:
            result = result.set_index("time")

        # Ensure both frames align on the same index (time)
        # For each source column, add it if missing or fill NaNs if present
        for col in source_cols:
            if col in grouped.columns:
                if col in result.columns:
                    # Fill missing values in result using aggregated sources
                    result[col] = result[col].where(result[col].notna(), grouped[col])
                else:
                    # Add aggregated source column
                    result[col] = grouped[col]

        if result_has_time_col:
            result = result.reset_index()
    return result


# Gusts are interpolated as their excess over the wind speed (gust minus
# wind speed, from the stations which report both), which is added to the
# interpolated wind speed: gusts and wind speeds often come from different
# stations, and their separate averages can contradict each other
_GUST_EXCESS = "__gust_excess"


def _add_gust_excess(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add the gust excess of the stations which report gusts and wind speeds
    """
    if Parameter.WPGT not in df or Parameter.WSPD not in df:
        return df
    df[_GUST_EXCESS] = (df[Parameter.WPGT] - df[Parameter.WSPD]).clip(lower=0)
    sources = [f"{p}_source" for p in (Parameter.WPGT, Parameter.WSPD)]
    if all(c in df for c in sources):
        # Model data if either value is model data
        df[f"{_GUST_EXCESS}_source"] = (
            df[sources[0]].astype("string").fillna("")
            + " "
            + df[sources[1]].astype("string").fillna("")
        ).str.strip()
    return df


def _point_gusts(df: pd.DataFrame) -> Optional[pd.DataFrame]:
    """
    Gusts of a station at the exact location of the point, per time, and
    whether it has a wind speed of its own
    """
    if Parameter.WPGT not in df or "distance" not in df:
        return None
    at_point = df.loc[(df["distance"] == 0) & df[Parameter.WPGT].notna()]
    if at_point.empty:
        return None
    own_wspd = (
        at_point[Parameter.WSPD].notna()
        if Parameter.WSPD in at_point
        else pd.Series(False, index=at_point.index)
    )
    return (
        pd.DataFrame({"wpgt": at_point[Parameter.WPGT], "own_wspd": own_wspd})
        .groupby(level="time")
        .first()
    )


def _apply_gust_excess(
    result: pd.DataFrame, point_gusts: Optional[pd.DataFrame] = None
) -> pd.DataFrame:
    """
    Gusts from the interpolated wind speed and gust excess, and never below
    the wind speed

    A station at the point is used as it is: where it has a gust, the gust
    is kept, even without a wind speed of its own. The wind speed
    interpolated from the other stations is then lowered to the gust if it's
    higher.
    """
    excess = result.pop(_GUST_EXCESS) if _GUST_EXCESS in result else None
    if Parameter.WPGT not in result or Parameter.WSPD not in result:
        return result
    wspd, wpgt = result[Parameter.WSPD], result[Parameter.WPGT]
    if excess is not None:
        wpgt = (wspd + excess).where(excess.notna() & wspd.notna(), wpgt)
    wpgt = wpgt.where(~(wpgt < wspd), wspd)
    if point_gusts is not None:
        point = point_gusts.reindex(result.index)
        measured = point["wpgt"]
        wpgt = measured.where(measured.notna(), wpgt)
        estimated = measured.notna() & ~point["own_wspd"].fillna(False).astype(bool)
        result[Parameter.WSPD] = wspd.where(~(estimated & (wspd > measured)), measured)
    result[Parameter.WPGT] = wpgt
    return result


def _apply_dew_point(
    result: pd.DataFrame, df: pd.DataFrame, nearest: Optional[pd.DataFrame] = None
) -> None:
    """
    Calculate the dew point from the interpolated temperature and humidity

    Separate averages of the stations' dew points and temperatures can
    contradict each other, as they often come from different stations. Dew
    points are only used where there is no temperature or humidity, or if the
    station is at the point (or the nearest neighbor is used).
    """
    temp, rhum, dwpt = Parameter.TEMP, Parameter.RHUM, Parameter.DWPT
    if dwpt not in result or temp not in result:
        return
    # Never above the temperature
    result[dwpt] = result[dwpt].mask(
        (result[dwpt] > result[temp]).fillna(False).astype(bool), result[temp]
    )
    if rhum not in result:
        return
    calculated = temp_rhum_to_dwpt(result[temp], result[rhum])
    at_point = df.loc[(df["distance"] == 0) & df[dwpt].notna()]
    direct = result.index.isin(at_point.index.get_level_values("time"))
    if nearest is not None and dwpt in nearest:
        direct |= result.index.isin(nearest.index[nearest[dwpt].notna()])
    use = calculated.notna().to_numpy(dtype=bool) & ~direct
    result[dwpt] = calculated.where(use, result[dwpt])
    times = result.index[use]
    rows = df.index.get_level_values("time").isin(times)
    sources = [df[f"{p}_source"].astype("string").fillna("") for p in (temp, rhum)]
    combined = (sources[0] + " " + sources[1]).str.strip()
    df[f"{dwpt}_source"] = combined.where(
        rows & (combined != ""), df[f"{dwpt}_source"].where(~rows)
    )


def _prepare_data_with_distances(
    df: pd.DataFrame, point: Point, elevation_weight: float
) -> pd.DataFrame:
    """
    Add distance and elevation calculations to the DataFrame
    """
    # Add distance column
    df["distance"] = get_distance(
        point.latitude, point.longitude, df["latitude"], df["longitude"]
    )

    # Add effective distance column if elevation is available
    if point.elevation is not None and "elevation" in df.columns:
        elev_diff = np.abs(df["elevation"] - point.elevation)
        df["effective_distance"] = np.sqrt(
            df["distance"] ** 2 + (elev_diff * elevation_weight) ** 2
        )
    else:
        df["effective_distance"] = df["distance"]

    # Add elevation difference column
    if "elevation" in df.columns and point.elevation is not None:
        df["elevation_diff"] = np.abs(df["elevation"] - point.elevation)
    else:
        df["elevation_diff"] = np.nan

    return df


def _should_use_nearest_neighbor(
    df: pd.DataFrame,
    point: Point,
    distance_threshold: Union[int, None],
    elevation_threshold: Union[int, None],
) -> bool:
    """
    Determine if nearest neighbor should be used based on thresholds
    """
    min_distance = df["distance"].min()
    use_nearest = distance_threshold is None or min_distance <= distance_threshold

    if use_nearest and point.elevation is not None and "elevation" in df.columns:
        min_elev_diff = np.abs(df["elevation"] - point.elevation).min()
        use_nearest = (
            elevation_threshold is None or min_elev_diff <= elevation_threshold
        )

    return use_nearest


def _get_categorical_columns(df: pd.DataFrame) -> list:
    """
    Identify categorical columns in the data (excluding source columns)
    """
    data_cols = [c for c in df.columns if not c.endswith("_source")]
    return [c for c in data_cols if c in CATEGORICAL_PARAMETERS]


def _interpolate_with_nearest_neighbor(
    df: pd.DataFrame,
    ts: TimeSeries,
    point: Point,
    distance_threshold: Union[int, None],
    elevation_threshold: Union[int, None],
) -> Optional[pd.DataFrame]:
    """
    Perform nearest neighbor interpolation with threshold filtering
    """
    distance_filter = (
        pd.Series([True] * len(df), index=df.index)
        if distance_threshold is None
        else (df["distance"] <= distance_threshold)
    )
    elevation_filter = (
        pd.Series([True] * len(df), index=df.index)
        if elevation_threshold is None or point.elevation is None
        else (np.abs(df["elevation"] - point.elevation) <= elevation_threshold)
    )
    df_filtered = df[distance_filter & elevation_filter]
    return nearest_neighbor(df_filtered, ts, point)


def _interpolate_with_adw_and_categorical(
    df: pd.DataFrame,
    ts: TimeSeries,
    point: Point,
    categorical_cols: list,
    power: float,
    model_weight: float,
) -> Optional[pd.DataFrame]:
    """
    Perform ADW interpolation for non-categorical parameters and nearest neighbor for categorical
    """
    # For categorical parameters, always use nearest neighbor
    if categorical_cols:
        df_categorical = nearest_neighbor(df, ts, point)
        # Keep only categorical columns that exist in the result
        existing_categorical = [
            c for c in categorical_cols if c in df_categorical.columns
        ]
        df_categorical = (
            df_categorical[existing_categorical]
            if existing_categorical
            else pd.DataFrame()
        )
    else:
        df_categorical = pd.DataFrame()

    # Perform ADW interpolation for all parameters
    adw_func = angular_distance_weighting(
        power=power,
        circular=CIRCULAR_PARAMETERS,
        conditional=CONDITIONAL_PARAMETERS,
        model_weight=model_weight,
        vector_lengths=VECTOR_LENGTHS,
    )
    df_adw = adw_func(df, ts, point)

    # Remove categorical columns from ADW result if they exist
    if not df_categorical.empty and df_adw is not None:
        # Drop categorical columns from ADW result
        adw_cols_to_keep = [c for c in df_adw.columns if c not in categorical_cols]
        df_adw = df_adw[adw_cols_to_keep] if adw_cols_to_keep else pd.DataFrame()

    # Combine categorical (nearest) and non-categorical (ADW) results
    if not df_categorical.empty and not df_adw.empty:
        return pd.concat([df_adw, df_categorical], axis=1)
    elif not df_categorical.empty:
        return df_categorical
    else:
        return df_adw


def _merge_interpolation_results(
    df_nearest: Optional[pd.DataFrame],
    df_adw: Optional[pd.DataFrame],
    use_nearest: bool,
) -> Optional[pd.DataFrame]:
    """
    Merge nearest neighbor and ADW results with appropriate priority
    """
    if use_nearest and df_nearest is not None and len(df_nearest) > 0:
        if df_adw is not None:
            # Combine nearest and ADW results, prioritizing nearest values
            return df_nearest.combine_first(df_adw)
        else:
            return df_nearest
    else:
        return df_adw


def _postprocess_result(
    result: pd.DataFrame, df: pd.DataFrame, ts: TimeSeries
) -> pd.DataFrame:
    """
    Post-process the interpolation result: drop location columns, add sources, format, reshape
    """
    # Drop location-related columns
    result = result.drop(LOCATION_COLUMNS, axis=1, errors="ignore")

    # Add source columns
    result = _add_source_columns(result, df)

    # Reshape by source
    result = reshape_by_source(result)

    # Add station index
    result["station"] = "$0001"
    result = result.set_index("station", append=True).reorder_levels(
        ["station", "time", "source"]
    )

    # Restore parameters that reshape_by_source() dropped, and reorder
    # columns to match the canonical schema order.
    # Note: reshape_by_source() melts the data and drops every row with a
    # NaN value before pivoting back into columns, so a parameter that is
    # entirely NaN across every station (e.g. one none of the interpolated
    # stations report at all) ends up with zero rows and never reappears as
    # a column in the pivoted result. Also, ts.parameters reflects ts's raw,
    # pre-fill internal DataFrame, so it doesn't reliably include such
    # parameters either. Derive the full parameter list from `df` (the
    # unfilled, enriched data that produced `result`) instead, and re-fill
    # any columns reshape_by_source() dropped as all-null -- mirroring the
    # fill+purge pattern already used in DataService.concat_fragments().
    parameters = [
        col
        for col in df.columns
        if not str(col).endswith("_source") and col not in LOCATION_COLUMNS
    ]
    result = schema_service.fill(result, parameters)
    result = schema_service.purge(result, parameters)

    # Format the result using schema_service to apply proper rounding
    result = schema_service.format(result, ts.granularity)

    return result


class _NotSet(Enum):
    """
    Default of deprecated arguments: not set
    """

    NOT_SET = "NOT_SET"


_NOT_SET = _NotSet.NOT_SET

# Thresholds which apply if only one of them is set
_PREVIOUS_THRESHOLDS = {"distance_threshold": 0, "elevation_threshold": 50}


def interpolate(
    ts: TimeSeries,
    point: Point,
    distance_threshold: Union[int, None, _NotSet] = _NOT_SET,
    elevation_threshold: Union[int, None, _NotSet] = _NOT_SET,
    elevation_weight: float = 300,
    power: float = 1.5,
    lapse_rate: Union[float, None] = 6.5,
    lapse_rate_threshold: Union[int, _NotSet] = _NOT_SET,
    model_weight: float = 0.5,
) -> TimeSeries:
    """
    Interpolate time series data spatially to a specific point.

    Values are a weighted average of the stations' values (angular distance
    weighting): weights decrease with distance, and stations in the same
    direction as other stations, seen from the point, share their weight.
    If the point has an elevation, the stations' temperatures are
    adjusted for their elevation difference to the point (lapse rate). Wind directions are averaged as
    wind vectors, with the wind speed as their length, so calm doesn't pull
    them to north. Precipitation and snow depth are interpolated
    conditionally: a time step is wet (or snow-covered) if the stations with
    precipitation (or snow) have at least half of the weight, and its amount
    is the weighted average of these stations only. Categorical
    parameters (cloud cover, weather condition code) use the nearest station
    with data. If a station is at the exact location of the point, its values
    are used directly (wherever it has data). Model data (forecasts and
    reanalyses) has half the weight of observations. Peak gusts are the
    interpolated wind speed plus the interpolated excess of the gusts over
    the wind speed, so they're never lower than the wind speed. Dew points are
    calculated from the interpolated temperature and relative humidity if the
    time series has both.

    The defaults were chosen by leave-one-out cross-validation at about 200
    weather stations (see the documentation's interpolation benchmarks).

    Parameters
    ----------
    ts : TimeSeries
        The time series to interpolate.
    point : Point
        The point to interpolate the data for.
    distance_threshold : int, optional
        Deprecated: interpolation is more accurate than the values of a
        nearby station. Maximum distance (in meters) of a station to use its
        values directly instead of interpolating them (nearest neighbor). If None, only the
        nearest station is used, regardless of its distance. To use a single
        station's data, pass a time series of that station only.
    elevation_threshold : int, optional
        Deprecated, see distance_threshold. Maximum elevation difference (in
        meters) of a station to use its values directly. If None, the
        elevation difference doesn't limit nearest neighbor.
    elevation_weight : float, optional
        Weight of the elevation difference in the distance calculation
        (default: 300). The effective distance is calculated as:
        sqrt(horizontal_distance^2 + (elevation_diff * elevation_weight)^2),
        so by default, 100 m of elevation difference count like 30 km.
    power : float, optional
        Power of the distance weights 1 / d^power (default: 1.5). Higher
        values give more weight to closer stations.
    lapse_rate : float, optional
        Lapse rate in °C per 1000 m for the elevation adjustment of
        temperatures (default: 6.5, the standard atmosphere's). If None, no
        adjustment is applied.
    lapse_rate_threshold : int, optional
        Deprecated: temperatures are adjusted whenever the point has an
        elevation. If set, no adjustment is applied unless the elevation
        difference between the point and at least one station is at least
        this many meters.
    model_weight : float, optional
        Factor of the weights of model data (forecasts and reanalyses, e.g.
        met.no forecasts or DWD MOSMIX) relative to observations, between 0
        and 1 (default: 0.5). Stations without a sensor for a parameter (e.g.
        precipitation stations) often have model data for it. With 1, model
        data counts like observations; with 0, it's used only where no
        station has an observation.

    Returns
    -------
    TimeSeries
        A TimeSeries with the interpolated data for the specified point
        (empty if no data is available).
    """
    use_thresholds = (
        distance_threshold is not _NOT_SET or elevation_threshold is not _NOT_SET
    )
    if use_thresholds:
        warnings.warn(
            "The distance_threshold and elevation_threshold arguments of "
            "ms.interpolate() are deprecated and will be removed in Meteostat 3: "
            "interpolation is more accurate than the values of a nearby station. "
            "To use a single station's data, pass a time series of that station.",
            DeprecationWarning,
            stacklevel=2,
        )

    # Thresholds of the nearest neighbor interpolation (if used)
    distance: Optional[int] = (
        _PREVIOUS_THRESHOLDS["distance_threshold"]
        if isinstance(distance_threshold, _NotSet)
        else distance_threshold
    )
    elevation: Optional[int] = (
        _PREVIOUS_THRESHOLDS["elevation_threshold"]
        if isinstance(elevation_threshold, _NotSet)
        else elevation_threshold
    )

    if lapse_rate_threshold is _NOT_SET:
        lapse_rate_threshold = 0
    else:
        warnings.warn(
            "The lapse_rate_threshold argument of ms.interpolate() is deprecated "
            "and will be removed in Meteostat 3: temperatures are adjusted "
            "whenever the point has an elevation.",
            DeprecationWarning,
            stacklevel=2,
        )

    if not 0 <= model_weight <= 1:
        raise ValueError("model_weight must be between 0 and 1")

    # Fetch DataFrame without filling synthetic gaps so interpolation uses
    # observed rows only, while still enriching them with location and source data
    df = ts.fetch(fill=False, location=True, sources=True)

    # If no data is returned, return None
    if df is None:
        logger.debug("No data available for interpolation. Returning empty TimeSeries.")
        return _create_timeseries(ts, point)

    # fetch() returns local times, but a time series holds its data in naive
    # UTC and converts it when it's fetched. Local rows also don't sit on full
    # hours in time zones like Asia/Kolkata (UTC+5:30), which would shift them
    # when they're grouped by hour
    if ts.timezone:
        df = df.tz_convert("UTC", level="time").tz_localize(None, level="time")

    # Prepare data with distance and elevation calculations
    df = _prepare_data_with_distances(df, point, elevation_weight)

    # Apply lapse rate if specified and elevation is available
    if (
        lapse_rate is not None
        and point.elevation is not None
        and df["elevation_diff"].max() >= lapse_rate_threshold
    ):
        logger.debug("Applying lapse rate correction.")
        df = apply_lapse_rate(df, point.elevation, lapse_rate)

    point_gusts = _point_gusts(df)
    df = _add_gust_excess(df)

    # Determine if nearest neighbor should be used
    use_nearest = use_thresholds and _should_use_nearest_neighbor(
        df, point, distance, elevation
    )

    # Identify categorical columns
    categorical_cols = _get_categorical_columns(df)
    logger.debug(f"Categorical columns identified: {categorical_cols}")

    # Perform interpolation
    df_nearest = None
    df_adw = None

    if use_nearest:
        logger.debug("Using nearest neighbor interpolation.")
        df_nearest = _interpolate_with_nearest_neighbor(
            df, ts, point, distance, elevation
        )

    # Use ADW if nearest neighbor doesn't provide complete data
    if (
        not use_nearest
        or df_nearest is None
        or len(df_nearest) == 0
        or df_nearest.isna().any().any()
    ):
        logger.debug("Using ADW interpolation.")
        df_adw = _interpolate_with_adw_and_categorical(
            df, ts, point, categorical_cols, power, model_weight
        )

    # Merge results
    result = _merge_interpolation_results(df_nearest, df_adw, use_nearest)

    # If no data is returned, return None
    if result is None or result.empty:
        return _create_timeseries(ts, point)

    result = _apply_gust_excess(result, point_gusts)
    _apply_dew_point(result, df, df_nearest if use_nearest else None)

    # Post-process result
    df = df.drop(columns=[_GUST_EXCESS, f"{_GUST_EXCESS}_source"], errors="ignore")
    result = _postprocess_result(result, df, ts)

    return _create_timeseries(ts, point, result)
