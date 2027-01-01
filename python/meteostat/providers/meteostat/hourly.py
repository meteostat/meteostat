"""
The code is licensed under the MIT license.
"""

from datetime import datetime
from typing import Optional

import pandas as pd

from meteostat.providers.meteostat.shared import (
    add_dew_point,
    handle_exceptions,
    not_found_as_none,
    read_csv_gz,
)
from meteostat.typing import ProviderRequest
from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.utils.data import reshape_by_source, safe_concat


ENDPOINT = config.hourly_endpoint


def get_ttl(_station: str, year: int) -> int:
    """
    Get TTL based on year

    Current + previous year = one day
    Else = 30 days
    """
    current_year = datetime.now().year
    return 60 * 60 * 24 if current_year - year < 2 else 60 * 60 * 24 * 30


@handle_exceptions
@cache_service.cache(get_ttl, "pickle", cache_none=True)
@not_found_as_none
def get_df(station: str, year: int) -> Optional[pd.DataFrame]:
    """
    Get CSV file from Meteostat and convert to DataFrame
    """
    file_url = ENDPOINT.format(station=station, year=str(year))

    df = read_csv_gz(file_url)

    time_cols = df.columns[0:4]
    df["time"] = pd.to_datetime(df[time_cols])
    df = df.drop(time_cols, axis=1).set_index("time")

    return reshape_by_source(df)


def fetch(req: ProviderRequest) -> Optional[pd.DataFrame]:
    """
    Fetch hourly weather data from Meteostat's central data repository
    """
    if req.start is None or req.end is None:
        return None

    # Get a list of relevant years
    years = range(req.start.year, req.end.year + 1)
    # Get list of annual DataFrames and concatenate into a single DataFrame
    df_yearly = [get_df(req.station.id, year) for year in years]
    return add_dew_point(safe_concat(df_yearly), req)
