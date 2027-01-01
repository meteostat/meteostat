"""
Meteostat real-time observations

Reads Meteostat's real-time observations file, which contains raw (not
aggregated or validated) reports of all weather stations from the last few
days. The file is regenerated every few minutes. Reports are aggregated to
hourly records.

The code is licensed under the MIT license.
"""

import time
from functools import lru_cache
from typing import Optional

import pandas as pd

from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.core.network import network_service
from meteostat.providers.meteostat.shared import add_dew_point
from meteostat.typing import ProviderRequest

INDEX = ["station", "time", "source"]


@cache_service.cache(lambda *_, **__: config.observations_ttl, "pickle")
def load_df(url: str) -> Optional[pd.DataFrame]:
    """
    Download and parse the observations Parquet file
    """
    df = network_service.get_parquet(url)

    # Use plain float columns, like all other raw provider data
    parameters = [column for column in df.columns if column not in INDEX]
    df[parameters] = df[parameters].astype("float64")
    df["time"] = pd.to_datetime(df["time"])

    return df.set_index(INDEX).sort_index()


@lru_cache(maxsize=1)
def _get_df(url: str, period: int) -> Optional[pd.DataFrame]:
    """
    Keep the observations file in memory for one period of
    ``config.observations_ttl`` seconds
    """
    return load_df(url)


def get_df(url: str) -> Optional[pd.DataFrame]:
    """
    Get the observations file, loading it at most once per
    ``config.observations_ttl`` seconds

    The file covers all stations, so a request for many stations loads it
    only once (also if the cache is disabled). Treat the returned DataFrame
    as read-only: it is shared between calls.
    """
    ttl = config.observations_ttl

    if ttl <= 0:
        return load_df(url)

    return _get_df(url, int(time.monotonic() // ttl))


def to_hourly(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate raw reports to hourly records per source

    Each report is assigned to the next full hour (e.g. 08:50 to 09:00,
    09:00 to 09:00). Per hour and source, the latest non-missing value of
    each parameter is used. This matches the hourly aggregation of
    sub-hourly sources (see ``enforce_freq``).
    """
    df = df.reset_index().sort_values("time", kind="stable")
    df["time"] = df["time"].dt.ceil("h")

    return df.groupby(["time", "source"], sort=True).last()


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    """
    Fetch hourly records of a weather station from the real-time observations
    """
    df = get_df(config.observations_endpoint)

    if df is None:
        return None

    try:
        raw = df.xs(req.station.id, level="station")
    except KeyError:
        return None

    return add_dew_point(to_hourly(raw), req)
