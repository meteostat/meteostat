"""
Inverse Distance Weighting (IDW) Interpolation

Implements IDW interpolation for spatial weather data with support for
elevation-weighted distance calculations.
"""

from typing import Callable

import numpy as np
import pandas as pd

from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries


def inverse_distance_weighting(
    power: float = 2.0,
) -> Callable:
    """
    Interpolate values using Inverse Distance Weighting (IDW).

    This method calculates interpolated values as a weighted average of nearby
    stations, where weights decrease with distance. Optionally incorporates
    elevation differences in the distance calculation.

    Parameters
    ----------
    power : float, optional
        Power parameter for IDW (default: 2.0). Higher values give more
        weight to closer stations.
    elevation_weight : float, optional
        Weight for elevation difference in distance calculation (default: 0.1).
        The effective distance is calculated as:
        sqrt(horizontal_distance^2 + (elevation_diff * elevation_weight)^2)

    Notes
    -----
    - If elevation data is missing for either the point or stations, only
    horizontal distance is used.
    - Stations with zero effective distance get weight of 1.0, all others get 0.
    - All numeric columns except location-related ones are interpolated.
    """

    def _get_df(
        df: pd.DataFrame,
        ts: TimeSeries,
        point: Point,
    ) -> pd.DataFrame:
        # Interpolate each timestamp separately, vectorized over all
        # timestamps and columns: a per-timestamp loop costs several pandas
        # operations per row and column, which dominates long series (e.g.
        # hourly data or the monthly data behind climate normals)
        if df.empty:
            return pd.DataFrame()

        # Rows usually arrive ordered by station, but a groupby with a freq
        # returns transformed rows ordered by time: sort first, so that they
        # stay aligned with the rows of df
        df = df.sort_index(level="time", sort_remaining=False)

        def grouped(data: pd.Series | pd.DataFrame):
            return data.groupby(pd.Grouper(level="time", freq=ts.freq))

        effective_distance = df["effective_distance"].astype(float)

        # Calculate weights using IDW formula: w = 1 / d^p
        # Handle zero distance case (station at exact location): if any
        # station of a timestamp is at the exact location, use only that
        # station. Rows without a distance get no weight (NaN), unless power
        # is 0: all stations have the same weight then, whatever their distance
        min_distance = grouped(effective_distance).transform("min")
        with np.errstate(divide="ignore", over="ignore"):
            idw_weights = 1.0 / (effective_distance**power)
        weights = pd.Series(
            np.where(
                min_distance == 0,
                (effective_distance == 0).astype(float),
                idw_weights,
            ),
            index=df.index,
        )

        # Skip timestamps without rows or whose weights sum to zero or NaN
        weight_sum = grouped(weights).sum()
        keep = (grouped(effective_distance).size() > 0) & (weight_sum > 0)

        # Normalize weights so they sum to 1 per timestamp
        weights = weights / grouped(weights).transform("sum")

        # Get numeric columns to interpolate (exclude location-related columns)
        location_cols = ["latitude", "longitude", "elevation", "distance"]
        numeric_cols = [
            col
            for col in df.columns
            if col not in location_cols and pd.api.types.is_numeric_dtype(df[col])
        ]

        # Weighted average for each numeric column, using only non-NaN values
        # (and re-normalizing the weights for them): NaN if there are none or
        # their weights sum to zero
        values = df[numeric_cols].astype(float)
        valid = values.notna() & weights.notna().to_numpy()[:, None]
        valid_weights = valid.astype(float).mul(weights.fillna(0.0), axis=0)
        weighted_sum = grouped(values.where(valid, 0.0) * valid_weights).sum()
        valid_weight_sum = grouped(valid_weights).sum()
        result = (weighted_sum / valid_weight_sum).where(
            (valid_weight_sum > 0) & valid_weight_sum.notna()
        )
        result = result[keep.reindex(result.index, fill_value=False)]

        if result.empty:
            return pd.DataFrame()

        # Add location information from the point
        result["latitude"] = point.latitude
        result["longitude"] = point.longitude
        if point.elevation is not None:
            result["elevation"] = point.elevation
        result["distance"] = 0  # Distance from point to itself

        # Keep the time index as it is: for granularities without a regular
        # frequency (e.g. normals, grouped by calendar month) it's a plain
        # int, which must not become a DatetimeIndex (that would silently
        # misinterpret an int as nanoseconds since the epoch)
        if isinstance(result.index, pd.DatetimeIndex):
            result.index.freq = None
        elif pd.api.types.is_integer_dtype(result.index):
            result.index = result.index.astype("int64")
        result.index.name = "time"
        return result

    return _get_df
