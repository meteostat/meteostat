"""
The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta
from typing import Optional

import pandas as pd

from meteostat.api.config import config
from meteostat.enumerations import TTL
from meteostat.providers.meteostat.shared import (
    handle_exceptions,
    not_found_as_none,
    read_csv_gz,
)
from meteostat.typing import ProviderRequest
from meteostat.core.cache import cache_service
from meteostat.utils.data import reshape_by_source

ENDPOINT = config.monthly_endpoint


# Time until the data of a month which just ended is complete
SETTLING_TIME = timedelta(days=7)


def cache_ttl(station: str) -> int:
    """
    Cache TTL of monthly data

    The month in progress may already have values, based on its first days.
    Files are therefore cached for a day only until the previous month is
    complete, and not kept beyond that point.
    """
    now = datetime.now()
    settled = datetime(now.year, now.month, 1) + SETTLING_TIME
    if now < settled:
        return TTL.DAY
    return min(TTL.MONTH, int((now - settled).total_seconds()))


@handle_exceptions
@cache_service.cache(cache_ttl, "pickle", cache_none=True)
@not_found_as_none
def get_df(station: str) -> Optional[pd.DataFrame]:
    """
    Get CSV file from Meteostat and convert to DataFrame
    """
    file_url = ENDPOINT.format(station=station)

    df = read_csv_gz(file_url)

    time_cols = df.columns[0:2]
    df["date"] = (
        df["year"].astype(str) + "-" + df["month"].astype(str).str.zfill(2) + "-01"
    )
    df["time"] = pd.to_datetime(df["date"])
    df = df.drop(time_cols, axis=1).drop("date", axis=1).set_index("time")

    return reshape_by_source(df)


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    """
    Fetch monthly weather data from Meteostat's central data repository
    """
    df = get_df(req.station.id)
    return df
