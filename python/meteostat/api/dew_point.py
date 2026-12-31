"""
Dew Point

Provides the dew_point() function for calculating the dew point from air
temperature and relative humidity.
"""

from typing import overload

import numpy as np
import pandas as pd

# Coefficients of the Magnus formula (Alduchov & Eskridge, 1996), as used
# for the reverse conversion in ``temp_dwpt_to_rhum()``
A = 17.625
B = 243.04


@overload
def dew_point(temp: pd.Series, rhum: pd.Series) -> pd.Series: ...


@overload
def dew_point(temp: float, rhum: float) -> float: ...


def dew_point(temp: pd.Series | float, rhum: pd.Series | float) -> pd.Series | float:
    """
    Calculate the dew point from air temperature and relative humidity

    Uses the Magnus formula with the coefficients of Alduchov and Eskridge
    (1996).

    Parameters
    ----------
    temp : pd.Series or float
        Air temperature in degrees Celsius
    rhum : pd.Series or float
        Relative humidity in percent. Values above 100 % count as 100 %.

    Returns
    -------
    pd.Series or float
        The dew point in degrees Celsius. It's missing (NaN) where one of the
        values is missing or the relative humidity isn't positive.
    """
    temperature = pd.to_numeric(pd.Series(temp), errors="coerce").astype("float64")
    humidity = pd.to_numeric(pd.Series(rhum), errors="coerce").astype("float64")
    humidity = humidity.where(humidity > 0).clip(upper=100)

    gamma = np.log(humidity / 100) + A * temperature / (B + temperature)
    result = B * gamma / (A - gamma)

    if isinstance(temp, pd.Series) or isinstance(rhum, pd.Series):
        return result.rename("dwpt")
    return float(result.iloc[0])
