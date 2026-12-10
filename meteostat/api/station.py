"""
Station Module

Provides the station() function for fetching a single weather station's
meta data directly from the Meteostat JSON endpoint (no stations database
download required).
"""

from typing import Any, Optional

from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.core.logger import logger
from meteostat.core.network import network_service, use_user_agent
from meteostat.typing import Station


@cache_service.cache(lambda *_, **__: config.station_ttl, "json")
def _fetch_station_json(station_id: str) -> Optional[dict[str, Any]]:
    """
    Fetch the raw JSON meta data of a weather station

    Returns None if the station does not exist. Raises on other HTTP errors.
    """
    url = config.station_endpoint.format(station=station_id)
    response = network_service.get(url)

    if response.status_code == 404:
        logger.info("Station '%s' not found at '%s'", station_id, url)
        return None

    response.raise_for_status()

    return response.json()


def _get_name(names: Any) -> Optional[str]:
    """
    Get the English station name, falling back to the first available name
    """
    if isinstance(names, str):
        return names
    if not isinstance(names, dict) or not names:
        return None
    return names.get("en") or next(iter(names.values()))


def station(
    station_id: str, cache: bool = True, user_agent: Optional[str] = None
) -> Optional[Station]:
    """
    Get meta data for a specific weather station

    The meta data is read directly from the Meteostat station endpoint
    (``config.station_endpoint``) and cached locally.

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

    with cache_service.enabled(cache), use_user_agent(user_agent):
        data = _fetch_station_json(station_id)

    if not data:
        return None

    location = data.get("location") or {}

    return Station(
        id=data.get("id", station_id),
        name=_get_name(data.get("name")),
        country=data.get("country"),
        region=data.get("region"),
        identifiers=data.get("identifiers") or {},
        latitude=location.get("latitude"),
        longitude=location.get("longitude"),
        elevation=location.get("elevation"),
        timezone=data.get("timezone"),
    )
