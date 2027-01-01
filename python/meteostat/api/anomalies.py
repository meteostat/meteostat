"""
Anomalies

Provides the anomalies() function for comparing time series with climate
normals.
"""

from typing import Optional

import numpy as np
import pandas as pd

from meteostat.api.timeseries import TimeSeries
from meteostat.core.aggregation import AGGREGATIONS
from meteostat.core.logger import logger
from meteostat.enumerations import Granularity, Parameter

# An absolute extreme of a single month or year can't be compared with the
# absolute extreme of a whole reference period
EXCLUDED = (Parameter.TXMN, Parameter.TXMX)

# How much of a year is needed to compare the totals of different stations
MIN_COVERAGE = 0.9
ROWS_PER_YEAR = {
    Granularity.HOURLY: 365 * 24,
    Granularity.DAILY: 365,
    Granularity.MONTHLY: 12,
    Granularity.ANNUAL: 1,
}


def anomalies(
    ts: TimeSeries, normals: TimeSeries, reference: Optional[TimeSeries] = None
) -> Optional[pd.DataFrame]:
    """
    Compare a time series with climate normals

    Each value is compared with what is normal for its time of the year:

    - Monthly data with the normal of the month
    - Annual data with the mean or total of the twelve normals
    - Hourly and daily data with a normal which is interpolated between the
      middles of the months, so that it doesn't jump at the end of a month.
      Totals (precipitation and sunshine duration) are compared with the
      month's normal divided by its days or hours. Normals don't include the
      diurnal cycle.

    Parameters
    ----------
    ts : TimeSeries
        Hourly, daily, monthly or annual data
    normals : TimeSeries
        Climate normals of the same station(s) or of a single location, e.g.
        the result of ``ms.normals()``
    reference : TimeSeries, optional
        For interpolated data: data for the same time and location, but
        interpolated from the stations which the normals are based on. Fewer
        stations have normals than data, and without this the difference
        between both groups of stations (e.g. a valley and a summit) would
        look like an anomaly. The normals are adjusted by the mean difference
        between ``ts`` and ``reference``, and those of totals by their ratio
        if there's about a year of data (90 %). Otherwise, the normals of
        totals aren't adjusted, and a warning is logged.

    Returns
    -------
    pd.DataFrame or None
        The time series with two additional columns for each parameter which
        has climate normals: ``<parameter>_normal`` and
        ``<parameter>_anomaly``, the difference from the normal. None if
        there's no data.
    """
    if normals.granularity is not Granularity.NORMALS:
        raise ValueError("Anomalies require climate normals, see ms.normals()")
    if ts.granularity is Granularity.NORMALS:
        raise ValueError("Climate normals have no anomalies")

    df = ts.fetch()
    if df is None:
        return None

    climate = normals.fetch()
    if climate is None:
        return df
    if "station" in climate.index.names and len(normals.stations) == 1:
        # Applies to the time series whatever its station is, like interpolated ones
        climate = climate.droplevel("station")
    baseline = reference.fetch() if reference is not None else None

    result = df.copy()
    time = pd.DatetimeIndex(df.index.get_level_values("time"))

    for column in df.columns:
        if column in EXCLUDED or column not in climate.columns:
            continue
        expected = pd.Series(np.nan, index=df.index, dtype="float64")
        if "station" not in climate.index.names:
            expected[:] = _expected(climate[column], time, ts.granularity)
        else:
            station = (
                df.index.get_level_values("station")
                if "station" in df.index.names
                else pd.Index([ts.stations.index[0]] * len(df))
            )
            for key in climate.index.get_level_values("station").unique():
                rows = station == key
                expected[rows] = _expected(
                    climate[column].xs(key, level="station"),
                    time[rows],
                    ts.granularity,
                )
        values = pd.to_numeric(df[column]).astype("float64")
        if reference is not None:
            expected = _adjust(expected, values, baseline, ts.granularity)
        # Shares of a month are small numbers, whose rounding errors would
        # add up in the total of a longer period
        shares = AGGREGATIONS.get(column) == "sum" and ts.granularity in (
            Granularity.HOURLY,
            Granularity.DAILY,
        )
        decimals = 3 if shares else 1
        result[f"{column}_normal"] = expected.round(decimals)
        result[f"{column}_anomaly"] = (values - expected).round(decimals)

    return result


def _adjust(
    expected: pd.Series,
    values: pd.Series,
    baseline: Optional[pd.DataFrame],
    granularity: Granularity,
) -> pd.Series:
    """
    Normals of the stations which the values come from, estimated from the
    normals of other stations and the data of both
    """
    column = str(values.name)
    if baseline is None or column not in baseline.columns:
        # Nothing to tell how much the stations differ
        return expected * np.nan
    other = pd.to_numeric(baseline[column]).astype("float64").reindex(values.index)
    known = values.notna() & other.notna()

    if AGGREGATIONS.get(column) == "sum":
        # The ratio of a few days or months says little
        enough = known.sum() >= MIN_COVERAGE * ROWS_PER_YEAR[granularity]
        total = float(other[known].sum())
        if not enough or total <= 0:
            logger.warning(
                "The normals of '%s' come from other stations than the data and "
                "can't be adjusted: this needs about a year of data",
                column,
            )
            return expected
        return expected * float(values[known].sum()) / total

    return expected + float((values[known] - other[known]).mean())


def _expected(
    normals: pd.Series, time: pd.DatetimeIndex, granularity: Granularity
) -> np.ndarray:
    """
    The normal values of a parameter at the given times
    """
    months = normals.reindex(range(1, 13)).astype("float64").to_numpy(na_value=np.nan)
    aggregation = AGGREGATIONS.get(str(normals.name), "mean")

    if granularity is Granularity.ANNUAL:
        # Missing if one of the months is
        year = months.sum() if aggregation == "sum" else months.mean()
        return np.full(len(time), year)

    dates = pd.Series(time).dt
    month = dates.month.to_numpy() - 1
    if granularity is Granularity.MONTHLY:
        return months[month]

    days = dates.days_in_month.to_numpy()
    if aggregation == "sum":
        hours = 24 if granularity is Granularity.HOURLY else 1
        return months[month] / days / hours

    # Between the middles of this month and of the previous or next one
    position = (dates.day.to_numpy() - 0.5) / days - 0.5
    other = (month + np.where(position < 0, -1, 1)) % 12
    return months[month] + (months[other] - months[month]) * np.abs(position)
