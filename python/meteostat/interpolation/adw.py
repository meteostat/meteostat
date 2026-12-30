"""
Angular Distance Weighting (ADW) Interpolation

Implements ADW interpolation for spatial weather data with support for
elevation-weighted distance calculations.
"""

from typing import Callable, Iterable, Mapping, Optional

import numpy as np
import pandas as pd

from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries
from meteostat.core.providers import provider_service

# Share of the (weighted) stations with precipitation from which a time step
# counts as wet (conditional interpolation)
WET_SHARE = 0.5


def angular_distance_weighting(
    power: float = 1.5,
    circular: Iterable[str] = (),
    conditional: Iterable[str] = (),
    model_weight: float = 0.5,
    vector_lengths: Optional[Mapping[str, str]] = None,
) -> Callable:
    """
    Interpolate values using Angular Distance Weighting (ADW).

    This method calculates interpolated values as a weighted average of nearby
    stations. A station's distance weight ``1 / d^p`` decreases with distance
    (inverse distance weighting, Shepard, 1968), and is multiplied by an
    angular factor ``1 + a`` that lowers the weight of stations in the same
    direction as other stations, seen from the point (Shepard, 1968;
    New et al., 2000):

    ``a_i = sum_j w_j (1 - cos(t_i - t_j)) / sum_j w_j`` (``j != i``),

    where ``w_j`` are the distance weights and ``t`` the directions of the
    stations from the point. The distance is the ``effective_distance``
    column of the data, which can include elevation differences. The factor
    is calculated for each timestamp and column from the stations with data.

    Parameters
    ----------
    power : float, optional
        Power of the distance weights (default: 1.5). Higher values give
        more weight to closer stations.
    circular : Iterable[str], optional
        Columns of directions in degrees (e.g. wind direction), which are
        averaged as unit vectors (the circular mean, see Mardia & Jupp, 2000)
        instead of as numbers: the mean of 350° and 10° is 0°, not 180°.
    vector_lengths : Mapping[str, str], optional
        For circular columns, the column of their vectors' lengths, e.g.
        ``{"wdir": "wspd"}``: wind directions are then averaged as wind
        vectors (the resultant wind), so calm (often reported as 0°) and
        light winds don't pull the mean direction. A direction without a
        length is left out. Without a length column, directions are averaged
        as unit vectors.
    conditional : Iterable[str], optional
        Columns of amounts that are often zero (e.g. precipitation or snow
        depth), which
        are interpolated in two steps (Thornton et al., 1997): a time step
        is wet if the stations with an amount greater than zero have at least
        half of the weight, and its amount is the weighted average of these
        stations' amounts only; otherwise it's zero. A plain weighted average
        would spread small amounts of any station to the location, which
        overestimates how often it rains.
    model_weight : float, optional
        Factor of the weights of model data (forecasts and reanalyses, e.g.
        met.no forecasts or DWD MOSMIX) relative to observations (default:
        0.5). It needs the ``<column>_source`` columns of the data. With 1,
        model data counts like observations; with 0, it's used only where
        no station has an observation.

    Notes
    -----
    - Stations at the exact location of the point (horizontal distance zero)
      are used alone, for each timestamp and column they have data for.
    - All numeric columns except location-related ones are interpolated.
    """
    circular = tuple(circular)
    vector_lengths = dict(vector_lengths or {})
    conditional = tuple(conditional)
    if not 0 <= model_weight <= 1:
        raise ValueError("model_weight must be between 0 and 1")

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

        # Distance weights: w = 1 / d^p. Rows without a
        # distance get no weight (NaN), unless power is 0: all stations have
        # the same weight then, whatever their distance
        with np.errstate(divide="ignore", over="ignore"):
            idw_weights = 1.0 / (effective_distance**power)

        # Stations at the exact location of the point (horizontal distance
        # zero) are used alone, for each timestamp and column they have data
        # for: their observations are kept as they are
        horizontal = (
            df["distance"].astype(float) if "distance" in df else effective_distance
        )
        at_point = (horizontal == 0).to_numpy()
        weights = pd.Series(np.where(at_point, 0.0, idw_weights), index=df.index).where(
            idw_weights.notna()
        )

        # Skip timestamps without rows or whose weights sum to zero or NaN
        any_weight = pd.Series(np.where(at_point, 1.0, idw_weights), index=df.index)
        keep = (grouped(effective_distance).size() > 0) & (
            grouped(any_weight).sum() > 0
        )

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

        # Helper columns: unit vectors of directions, and the occurrence and
        # (wet-only) amounts of conditional columns
        helpers = {}
        for col in circular:
            if col in values.columns:
                rad = np.radians(values.pop(col))
                length = vector_lengths.get(col)
                scale = (
                    df[length].astype(float).clip(lower=0)
                    if length is not None and length in df.columns
                    else 1.0
                )
                helpers[f"__sin_{col}"] = np.sin(rad) * scale
                helpers[f"__cos_{col}"] = np.cos(rad) * scale
        for col in conditional:
            if col in values.columns:
                amount = values.pop(col)
                helpers[f"__wet_{col}"] = (
                    (amount > 0).astype(float).where(amount.notna())
                )
                helpers[f"__amount_{col}"] = amount.where(amount > 0)
        if helpers:
            values = pd.concat([values, pd.DataFrame(helpers)], axis=1)
        valid = values.notna() & weights.notna().to_numpy()[:, None]
        valid_weights = valid.astype(float).mul(weights.fillna(0.0), axis=0)
        valid_weights *= _angular_factor(df, point, valid_weights, conditional, grouped)
        if model_weight != 1:
            valid_weights *= _model_factor(df, valid_weights.columns, model_weight)
        if at_point.any():
            valid_at_point = (valid & at_point[:, None]).astype(float)
            has_point = grouped(valid_at_point).transform("max") > 0
            valid_weights = valid_weights.where(~has_point, valid_at_point)
        weighted_sum = grouped(values.where(valid, 0.0) * valid_weights).sum()
        valid_weight_sum = grouped(valid_weights).sum()
        result = (weighted_sum / valid_weight_sum).where(
            (valid_weight_sum > 0) & valid_weight_sum.notna()
        )
        result = result[keep.reindex(result.index, fill_value=False)]

        for col in circular:
            if f"__sin_{col}" in result.columns:
                sin = result.pop(f"__sin_{col}")
                cos = result.pop(f"__cos_{col}")
                direction = np.degrees(np.arctan2(sin, cos)) % 360
                # Opposite directions which cancel out, and calm, have no mean
                # direction
                result[col] = direction.where(np.hypot(sin, cos) > 1e-9)
        for col in conditional:
            if f"__wet_{col}" in result.columns:
                wet = result.pop(f"__wet_{col}")
                amount = result.pop(f"__amount_{col}")
                result[col] = amount.where(wet >= WET_SHARE, 0.0).where(wet.notna())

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


def _angular_factor(
    df: pd.DataFrame,
    point: Point,
    weights: pd.DataFrame,
    conditional: tuple,
    grouped: Callable,
) -> pd.DataFrame:
    """
    The angular factor 1 + a of each row and column

    Uses sum_j w_j cos(t_i - t_j) = cos(t_i) C + sin(t_i) S, where C and S
    are the sums of w_j cos(t_j) and w_j sin(t_j) of the timestamp, so the
    factor is vectorized over all timestamps and columns.
    """
    if "latitude" not in df or "longitude" not in df:
        return pd.DataFrame(1.0, index=weights.index, columns=weights.columns)

    # Directions of the stations from the point (local equirectangular
    # projection, accurate enough for nearby stations)
    dlon = (df["longitude"].astype(float) - point.longitude + 180) % 360 - 180
    x = dlon * 111.32 * np.cos(np.radians(point.latitude))
    y = (df["latitude"].astype(float) - point.latitude) * 110.57
    angle = np.arctan2(y, x).to_numpy()
    cos, sin = np.cos(angle), np.sin(angle)

    # The amounts of conditional columns use the weights of all stations
    # with data, wet or dry
    pattern = weights.copy()
    for col in conditional:
        if f"__amount_{col}" in pattern.columns:
            pattern[f"__amount_{col}"] = pattern[f"__wet_{col}"]

    total = grouped(pattern).transform("sum")
    c = grouped(pattern.mul(cos, axis=0)).transform("sum")
    s = grouped(pattern.mul(sin, axis=0)).transform("sum")
    # Sums over the other stations (j != i)
    others = total - pattern
    similarity = c.mul(cos, axis=0) + s.mul(sin, axis=0) - pattern
    with np.errstate(divide="ignore", invalid="ignore"):
        a = 1 - similarity / others
    return 1 + a.where(others > 0, 0.0).fillna(0.0)


# Helper columns of a column (circular and conditional columns)
_HELPER_PREFIXES = ("__sin_", "__cos_", "__wet_", "__amount_")

# Factor of model data with model_weight 0: so small that observations
# decide wherever there are any, but model data still counts where there
# are none
_MIN_MODEL_WEIGHT = 1e-9


def _model_factor(
    df: pd.DataFrame, columns: pd.Index, model_weight: float
) -> pd.DataFrame:
    """
    The weight factor of each row and column: model_weight for model data
    (by the column's source), else 1
    """
    weight = max(model_weight, _MIN_MODEL_WEIGHT)
    factors = {}
    masks: dict[str, np.ndarray] = {}
    for col in columns:
        base = col
        for prefix in _HELPER_PREFIXES:
            if col.startswith(prefix):
                base = col[len(prefix) :]
                break
        source = f"{base}_source"
        if source not in df:
            factors[col] = np.ones(len(df))
            continue
        if source not in masks:
            sources = pd.Index(df[source].astype("string").fillna(""))
            masks[source] = provider_service.model_mask(sources)
        factors[col] = np.where(masks[source], weight, 1.0)
    return pd.DataFrame(factors, index=df.index, columns=columns)
