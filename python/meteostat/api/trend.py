"""
Trends

Provides the trend() function for the linear trend of annual data.
"""

from dataclasses import dataclass
from typing import Optional

import numpy as np
import pandas as pd

from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Granularity, Parameter

# Fewer years say little about a trend, which internal variability dominates
MIN_YEARS = 30

# A record starts where at least half of the years of this window have a value
WINDOW = 20


@dataclass(frozen=True)
class Trend:
    """
    A linear trend of annual data
    """

    start: int  # First year
    end: int  # Last year
    slope: float  # Change per decade
    start_value: float  # Value of the trend line in the first year
    end_value: float  # Value of the trend line in the last year
    significant: bool  # Distinguishable from random variations (95 %)

    @property
    def change(self) -> float:
        """
        Change between the first and the last year
        """
        return self.end_value - self.start_value


def trend(
    ts: TimeSeries, parameter: Parameter | str = Parameter.TEMP
) -> Optional[Trend]:
    """
    Calculate the linear trend of annual data

    Uses the method of least squares. As consecutive years aren't
    independent, the significance is based on an effective number of years
    which is reduced by the autocorrelation of the residuals (Santer et al.,
    2000, https://doi.org/10.1029/1999JD901105). The test aims at 95 %, but is
    less strict for short records with a strong autocorrelation.

    A few isolated years long before or after the actual record are
    ignored.

    Trends are only meaningful for a single weather station: which stations
    contribute to interpolated data changes over time.

    Parameters
    ----------
    ts : TimeSeries
        Annual data of a single weather station
    parameter : Parameter or str, optional
        The parameter (default: TEMP)

    Returns
    -------
    Trend or None
        The trend, or None if there are less than 30 years with data
    """
    if ts.granularity is not Granularity.ANNUAL:
        raise ValueError("Trends require annual data, see ms.annual()")
    if len(ts.stations) > 1:
        raise ValueError("Trends require data of a single weather station")

    df = ts.fetch()
    if df is None or parameter not in df.columns:
        return None

    values = df[parameter].dropna().astype("float64")
    years = pd.Series(values.index.get_level_values("time")).dt.year.to_numpy()
    # The end first: the start of the record depends on it
    last = len(years) - _record_start(-years[::-1])
    first = _record_start(years[:last])
    x = years[first:last].astype("float64")
    y = values.to_numpy()[first:last]
    n = len(x)
    if n < MIN_YEARS:
        return None

    dx = x - x.mean()
    sxx = float((dx**2).sum())
    slope = float((dx * (y - y.mean())).sum()) / sxx
    line = y.mean() + slope * dx
    residuals = y - line
    sse = float((residuals**2).sum())

    # Only years which follow each other, not those before and after a gap
    products = (residuals[1:] * residuals[:-1])[np.diff(x) == 1]
    autocorrelation = max(0.0, float(products.sum()) / sse) if sse else 0.0
    effective = max(3.0, n * (1 - autocorrelation) / (1 + autocorrelation))
    error = float(np.sqrt(sse / (effective - 2) / sxx))

    return Trend(
        start=int(x[0]),
        end=int(x[-1]),
        slope=slope * 10,
        start_value=float(line[0]),
        end_value=float(line[-1]),
        significant=abs(slope) > _t_quantile(effective - 2) * error,
    )


def _t_quantile(degrees: float) -> float:
    """
    97.5 % quantile of the t distribution (Cornish-Fisher expansion)
    """
    z = 1.959964
    return (
        z
        + (z**3 + z) / (4 * degrees)
        + (5 * z**5 + 16 * z**3 + 3 * z) / (96 * degrees**2)
        + (3 * z**7 + 19 * z**5 + 17 * z**3 - 15 * z) / (384 * degrees**3)
    )


def _record_start(years: np.ndarray) -> int:
    """
    Position of the first year from which on at least half of the years of a
    window have a value
    """
    for position, year in enumerate(years):
        window = min(WINDOW, years[-1] - year + 1)
        if ((years >= year) & (years < year + window)).sum() * 2 >= window:
            return position
    return 0
