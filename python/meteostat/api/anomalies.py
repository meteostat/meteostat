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
from meteostat.enumerations import Granularity, Parameter

# An absolute extreme of a single month or year can't be compared with the
# absolute extreme of a whole reference period
EXCLUDED = (Parameter.TXMN, Parameter.TXMX)


def anomalies(ts: TimeSeries, normals: TimeSeries) -> Optional[pd.DataFrame]:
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

    reference = normals.fetch()
    if reference is None:
        return df

    result = df.copy()
    time = pd.DatetimeIndex(df.index.get_level_values("time"))

    for column in df.columns:
        if column in EXCLUDED or column not in reference.columns:
            continue
        expected = pd.Series(np.nan, index=df.index, dtype="float64")
        if "station" not in reference.index.names:
            expected[:] = _expected(reference[column], time, ts.granularity)
        else:
            station = (
                df.index.get_level_values("station")
                if "station" in df.index.names
                else pd.Index([ts.stations.index[0]] * len(df))
            )
            for key in reference.index.get_level_values("station").unique():
                rows = station == key
                expected[rows] = _expected(
                    reference[column].xs(key, level="station"),
                    time[rows],
                    ts.granularity,
                )
        values = pd.to_numeric(df[column]).astype("float64")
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

    month = time.month.to_numpy() - 1
    if granularity is Granularity.MONTHLY:
        return months[month]

    days = time.days_in_month.to_numpy()
    if aggregation == "sum":
        hours = 24 if granularity is Granularity.HOURLY else 1
        return months[month] / days / hours

    # Between the middles of this month and of the previous or next one
    position = (time.day.to_numpy() - 0.5) / days - 0.5
    other = (month + np.where(position < 0, -1, 1)) % 12
    return months[month] + (months[other] - months[month]) * np.abs(position)
