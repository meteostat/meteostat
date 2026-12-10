"""
Meteostat real-time observations

Reads Meteostat's real-time observations file, which contains raw (not
aggregated or validated) reports of all weather stations from the last few
days. The file is regenerated every few minutes.

The code is licensed under the MIT license.
"""

from io import BytesIO
from typing import Optional

import pandas as pd

from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.core.logger import logger
from meteostat.core.network import network_service
from meteostat.typing import ObservationsRequest

INDEX = ["station", "time", "source"]


@cache_service.cache(lambda *_, **__: config.observations_ttl, "pickle")
def get_df(url: str) -> pd.DataFrame:
    """
    Download and parse the observations Parquet file
    """
    logger.info("Downloading observations Parquet file from '%s'", url)

    response = network_service.get(url)
    response.raise_for_status()

    df = pd.read_parquet(BytesIO(response.content), engine="pyarrow")

    # Use plain float columns, like all other raw provider data
    parameters = [column for column in df.columns if column not in INDEX]
    df[parameters] = df[parameters].astype("float64")
    df["time"] = pd.to_datetime(df["time"])

    return df.set_index(INDEX).sort_index()


def fetch(req: ObservationsRequest) -> Optional[pd.DataFrame]:
    """
    Fetch real-time observations of all or selected stations
    """
    df = get_df(config.observations_endpoint)

    if req.station is not None:
        df = df.loc[df.index.get_level_values("station").isin(req.station)]

    return df
