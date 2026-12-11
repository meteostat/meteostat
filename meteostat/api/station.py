"""
Station Module

Provides the station() function for getting a single weather station's
meta data from the Meteostat stations Parquet file.
"""

from typing import Any, Dict, List, Optional

import pandas as pd

from meteostat.api.stations import stations
from meteostat.typing import Station

COLUMNS = [
    "name",
    "country",
    "region",
    "latitude",
    "longitude",
    "elevation",
    "timezone",
    "identifiers",
]


def _value(value: Any) -> Any:
    """
    Convert missing values to None and NumPy scalars to Python types
    """
    if value is None or pd.isna(value):
        return None
    return value.item() if hasattr(value, "item") else value


def _to_station(station_id: str, row: pd.Series) -> Station:
    """
    Convert a row of the stations DataFrame to a Station object
    """
    identifiers = {
        key.removeprefix("identifiers_"): str(value)
        for key, value in row.items()
        if isinstance(key, str)
        and key.startswith("identifiers_")
        and _value(value) is not None
    }

    return Station(
        id=station_id,
        name=_value(row.get("name")),
        country=_value(row.get("country")),
        region=_value(row.get("region")),
        identifiers=identifiers,
        latitude=_value(row.get("latitude")),
        longitude=_value(row.get("longitude")),
        elevation=_value(row.get("elevation")),
        timezone=_value(row.get("timezone")),
    )


def get_stations(
    station_ids: List[str], cache: bool = True, user_agent: Optional[str] = None
) -> Dict[str, Station]:
    """
    Get meta data for multiple weather stations with a single file read

    Returns a mapping of station ID to Station. Unknown IDs are left out.
    """
    df = stations(COLUMNS, cache=cache, user_agent=user_agent)
    found = df.index.intersection(pd.Index(station_ids).unique())

    return {
        station_id: _to_station(station_id, df.loc[station_id]) for station_id in found
    }


def station(
    station_id: str, cache: bool = True, user_agent: Optional[str] = None
) -> Optional[Station]:
    """
    Get meta data for a specific weather station

    The meta data is read from the Meteostat stations Parquet file
    (``config.stations_parquet_endpoint``), which is cached locally.

    Parameters
    ----------
    station_id : str
        The Meteostat station ID (e.g. "10637")
    cache : bool, optional
        Use the local cache for this call. Defaults to True. The cache is
        never used if ``config.cache_enable`` is False.
    user_agent : str, optional
        User-Agent sent with this call's HTTP requests to identify your
        application. Defaults to ``config.user_agent``.

    Returns
    -------
    Station or None
        The station's meta data, or None if the station does not exist
    """
    station_id = station_id.strip() if isinstance(station_id, str) else ""

    if not station_id:
        return None

    return get_stations([station_id], cache=cache, user_agent=user_agent).get(
        station_id
    )
