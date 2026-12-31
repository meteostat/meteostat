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
def dew_point(temp: pd.Series, rhum: pd.Series | float) -> pd.Series: ...


@overload
def dew_point(temp: float, rhum: pd.Series) -> pd.Series: ...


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
    index = next((v.index for v in (temp, rhum) if isinstance(v, pd.Series)), None)
    temperature = _series(temp, index)
    humidity = _series(rhum, index)
    humidity = humidity.where(humidity > 0).clip(upper=100)

    gamma = np.log(humidity / 100) + A * temperature / (B + temperature)
    result = B * gamma / (A - gamma)

    if index is not None:
        return result.rename("dwpt")
    return float(result.iloc[0])


def _series(values: pd.Series | float, index: pd.Index | None) -> pd.Series:
    """
    Values as floating point numbers, a single one repeated for each row
    """
    if not isinstance(values, pd.Series):
        if not pd.api.types.is_scalar(values):
            raise TypeError("Dew points require pandas Series or numbers")
        values = pd.Series(values, index=[0] if index is None else index)
    return pd.to_numeric(values, errors="coerce").astype("float64")
