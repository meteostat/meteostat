"""
Climate Classification

Provides the koppen() function for the Köppen-Geiger climate class of a
location.
"""

from typing import Optional

import numpy as np

from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Granularity, Parameter


def koppen(normals: TimeSeries) -> Optional[str]:
    """
    Get the Köppen-Geiger climate class from climate normals

    Uses the criteria of Peel et al. (2007,
    https://doi.org/10.5194/hess-11-1633-2007), which separate temperate and
    continental climates at 0 °C.

    Parameters
    ----------
    normals : TimeSeries
        Climate normals of a single weather station or location with the
        parameters TEMP and PRCP

    Returns
    -------
    str or None
        The climate class, e.g. "Cfb", or None if a month has no temperature
        or precipitation normal
    """
    if normals.granularity is not Granularity.NORMALS:
        raise ValueError("The climate class requires normals, see ms.normals()")
    if len(normals.stations) != 1:
        raise ValueError("The climate class requires normals of a single location")

    df = normals.fetch()
    if df is None or not {Parameter.TEMP, Parameter.PRCP} <= set(df.columns):
        return None

    df = df.droplevel("station") if "station" in df.index.names else df
    df = df.reindex(range(1, 13))
    temp = df[Parameter.TEMP].astype("float64").to_numpy(na_value=np.nan)
    prcp = df[Parameter.PRCP].astype("float64").to_numpy(na_value=np.nan)
    if np.isnan(temp).any() or np.isnan(prcp).any():
        return None

    return _classify(temp, prcp, float(normals.stations["latitude"].iloc[0]))


def _classify(temp: np.ndarray, prcp: np.ndarray, latitude: float) -> str:
    """
    Climate class of twelve monthly temperatures (°C) and precipitation
    totals (mm)
    """
    hottest, coldest = temp.max(), temp.min()

    # Polar climates
    if hottest < 10:
        return "ET" if hottest > 0 else "EF"

    # Summer is the warmer half-year: April to September or October to March
    april_september = np.isin(np.arange(1, 13), range(4, 10))
    difference = temp[april_september].mean() - temp[~april_september].mean()
    if np.isclose(difference, 0):
        difference = 1 if latitude >= 0 else -1
    is_summer = april_september if difference > 0 else ~april_september
    summer, winter = prcp[is_summer], prcp[~is_summer]
    total = prcp.sum()

    # Arid climates: the threshold depends on temperature and season
    share = summer.sum() / total if total > 0 else 0.5
    threshold = 20 * temp.mean() + (280 if share >= 0.7 else 0 if share <= 0.3 else 140)
    if total < threshold:
        arid = "W" if total < threshold / 2 else "S"
        return f"B{arid}{'h' if temp.mean() >= 18 else 'k'}"

    # Tropical climates
    if coldest >= 18:
        if prcp.min() >= 60:
            return "Af"
        return "Am" if prcp.min() >= 100 - total / 25 else "Aw"

    # Temperate and continental climates
    group = "C" if coldest > 0 else "D"

    dry_summer = summer.min() < 40 and summer.min() < winter.max() / 3
    dry_winter = winter.min() < summer.max() / 10
    if dry_summer and dry_winter:
        dry_summer = summer.sum() < winter.sum()
        dry_winter = not dry_summer
    season = "s" if dry_summer else "w" if dry_winter else "f"

    if hottest >= 22:
        heat = "a"
    elif (temp >= 10).sum() >= 4:
        heat = "b"
    elif group == "D" and coldest < -38:
        heat = "d"
    else:
        heat = "c"

    return f"{group}{season}{heat}"
