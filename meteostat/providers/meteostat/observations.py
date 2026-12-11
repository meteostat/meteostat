"""
Meteostat real-time observations

Reads Meteostat's real-time observations file, which contains raw (not
aggregated or validated) reports of all weather stations from the last few
days. The file is regenerated every few minutes.

The code is licensed under the MIT license.
"""

from typing import Optional

import pandas as pd

from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.core.network import network_service
from meteostat.typing import ObservationsRequest
from meteostat.utils.data import filter_index

INDEX = ["station", "time", "source"]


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


def fetch(req: ObservationsRequest) -> Optional[pd.DataFrame]:
    """
    Fetch real-time observations of all or selected stations
    """
    df = load_df(config.observations_endpoint)

    return filter_index(df, "station", req.station)
