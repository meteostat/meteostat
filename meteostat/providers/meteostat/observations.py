"""
Meteostat real-time observations

Reads Meteostat's real-time observations file, which contains raw (not
aggregated or validated) reports of all weather stations from the last few
days. The file is regenerated every few minutes.

The code is licensed under the MIT license.
"""

import time
from typing import Dict, Optional, Tuple

import pandas as pd

from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.core.network import network_service
from meteostat.typing import ObservationsRequest
from meteostat.utils.data import filter_index

INDEX = ["station", "time", "source"]

# Parsed files kept in memory: URL -> (monotonic load time, DataFrame)
_memory: Dict[str, Tuple[float, pd.DataFrame]] = {}


@cache_service.cache(lambda *_, **__: config.observations_ttl, "pickle")
def load_df(url: str) -> pd.DataFrame:
    """
    Download and parse the observations Parquet file
    """
    df = network_service.get_parquet(url)

    # Use plain float columns, like all other raw provider data
    parameters = [column for column in df.columns if column not in INDEX]
    df[parameters] = df[parameters].astype("float64")
    df["time"] = pd.to_datetime(df["time"])

    return df.set_index(INDEX).sort_index()


def get_df(url: str) -> pd.DataFrame:
    """
    Get the observations DataFrame, loading the file at most once per
    ``config.observations_ttl`` seconds and process

    The file covers all stations, and the hourly provider asks for it once per
    station. The in-memory copy also works if the disk cache is disabled, so a
    request for many stations downloads the file only once.

    Treat the result as read-only: it is shared between calls.
    """
    entry = _memory.get(url)
    if entry is not None and time.monotonic() - entry[0] < config.observations_ttl:
        return entry[1]

    df = load_df(url)
    _memory[url] = (time.monotonic(), df)

    return df


def clear_memory() -> None:
    """
    Drop the in-memory copies of the observations file
    """
    _memory.clear()


def fetch(req: ObservationsRequest) -> Optional[pd.DataFrame]:
    """
    Fetch real-time observations of all or selected stations
    """
    df = get_df(config.observations_endpoint)
    filtered = filter_index(df, "station", req.station)

    # Never hand out the shared in-memory DataFrame itself
    return filtered.copy() if filtered is df else filtered
