"""
The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional

import pandas as pd

from meteostat.api.observations import observations
from meteostat.providers.meteostat.shared import filter_model_data, handle_exceptions
from meteostat.typing import ProviderRequest
from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.core.logger import logger
from meteostat.core.providers import provider_service
from meteostat.enumerations import Grade
from meteostat.utils.data import (
    observations_to_hourly,
    reshape_by_source,
    safe_concat,
)


ENDPOINT = config.hourly_endpoint

# Only check real-time observations for requests ending after this window
# (the observations file covers the last few days)
OBSERVATIONS_WINDOW = timedelta(days=3)


def get_ttl(_station: str, year: int) -> int:
    """
    Get TTL based on year

    Current + previous year = one day
    Else = 30 days
    """
    current_year = datetime.now().year
    return 60 * 60 * 24 if current_year - year < 2 else 60 * 60 * 24 * 30


@cache_service.cache(get_ttl, "pickle")
@handle_exceptions
def get_df(station: str, year: int) -> Optional[pd.DataFrame]:
    """
    Get CSV file from Meteostat and convert to DataFrame
    """
    file_url = ENDPOINT.format(station=station, year=str(year))

    df = pd.read_csv(file_url, sep=",", compression="gzip")

    time_cols = df.columns[0:4]
    df["time"] = pd.to_datetime(df[time_cols])
    df = df.drop(time_cols, axis=1).set_index("time")

    return reshape_by_source(df)


def _is_observation(source: str) -> bool:
    """
    Check if a source is an observation (i.e. not model or forecast data)
    """
    for provider_id in source.split(" "):
        provider = provider_service.get_provider(provider_id)
        if provider is not None and provider.grade in (
            Grade.FORECAST,
            Grade.ANALYSIS,
        ):
            return False
    return True


def get_recent(station: str, df: Optional[pd.DataFrame]) -> Optional[pd.DataFrame]:
    """
    Get hourly records from Meteostat's real-time observations

    Only hours which are not covered by observations in the regular hourly
    data (``df``) are returned. Validated data always takes precedence.
    """
    try:
        # Keep raw values: the hourly data is validated later on
        raw = observations([station]).fetch(clean=False)
    except Exception:
        logger.warning(
            'Could not load real-time observations for station "%s"',
            station,
            exc_info=True,
        )
        return None

    if raw is None or raw.empty:
        return None

    recent = observations_to_hourly(raw).droplevel("station")

    if df is not None and not df.empty:
        sources = df.index.get_level_values("source")
        observed = df.index.get_level_values("time")[sources.map(_is_observation)]
        recent = recent[~recent.index.get_level_values("time").isin(observed)]

    return recent if not recent.empty else None


@filter_model_data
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
    df = safe_concat(df_yearly)

    # Fill the most recent hours with real-time observations
    now = datetime.now(timezone.utc).replace(tzinfo=None)
    if req.end >= now - OBSERVATIONS_WINDOW:
        df = safe_concat([df, get_recent(req.station.id, df)])

    return df
