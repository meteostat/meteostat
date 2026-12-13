"""
Offline test data

Small extracts of the Meteostat datasets (``tests/data``): eleven weather
stations (eight around Frankfurt am Main), their inventory and hourly
(2024-01-01 to 2024-01-03), daily (January 2024) and monthly (1991 to 2024)
data of five of them. Unit tests never access the network.
"""

from functools import cache
from pathlib import Path

import pandas as pd

DATA = Path(__file__).parent / "data"

# Stations with time series data in tests/data
TIMESERIES_STATIONS = ["10637", "D1424", "10640", "10641", "D3136"]


@cache
def _stations() -> pd.DataFrame:
    df = pd.read_csv(DATA / "stations.csv", dtype=str, keep_default_na=False)
    df = df.replace("", None).set_index("id")
    df["latitude"] = df["latitude"].astype(float)
    df["longitude"] = df["longitude"].astype(float)
    df["elevation"] = df["elevation"].astype("Int64")
    return df


def stations() -> pd.DataFrame:
    """
    Stations, like ``ms.stations()``
    """
    return _stations().copy()


@cache
def _inventory() -> pd.DataFrame:
    df = pd.read_csv(DATA / "inventory.csv", dtype={"station": str})
    df["start"] = pd.to_datetime(df["start"])
    df["end"] = pd.to_datetime(df["end"])
    return df.set_index(["station", "provider", "parameter"]).sort_index()


def inventory() -> pd.DataFrame:
    """
    Inventory of all stations, like ``ms.inventory().df``
    """
    return _inventory().copy()


@cache
def _timeseries(granularity: str, station: str) -> pd.DataFrame | None:
    path = DATA / f"{granularity}_{station}.csv"
    if not path.exists():
        return None
    df = pd.read_csv(path, index_col="time", parse_dates=["time"])
    for column in df.columns:
        if column.endswith("_source"):
            df[column] = df[column].astype("string")
        else:
            df[column] = df[column].astype("Float64")
    return df


def timeseries(granularity: str, station: str) -> pd.DataFrame | None:
    """
    Metric time series with ``<parameter>_source`` columns, indexed by time
    (UTC for hourly data), like ``ts.fetch(sources=True)``
    """
    df = _timeseries(granularity, station)
    return None if df is None else df.copy()
