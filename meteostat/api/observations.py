"""
Observations Module

Provides the observations() function for accessing raw real-time
observations of one or more weather stations.
"""

from typing import List, Optional, Union

import pytz

from meteostat.api.observationset import Observations
from meteostat.core.cache import cache_service
from meteostat.core.data import data_service
from meteostat.enumerations import Provider
from meteostat.typing import ObservationsRequest


def observations(
    station: Optional[Union[str, List[str]]] = None,
    timezone: Optional[str] = None,
    providers: Optional[List[Provider]] = None,
    cache: bool = True,
) -> Observations:
    """
    Access raw real-time observations

    Observations are neither aggregated nor validated at the source. Times
    are not rounded to the full hour (e.g. 08:50 for METAR reports). A
    station can have multiple rows for the same time if several sources
    reported at that time.

    Parameters
    ----------
    station : str or list of str, optional
        One or more Meteostat station IDs. Defaults to all stations.
    timezone : str, optional
        Time zone of the returned times (e.g. "Europe/Berlin"). If None,
        times are naive and in UTC.
    providers : list of Provider, optional
        The observation providers to use. Defaults to Meteostat's real-time
        observations file (``Provider.OBSERVATIONS``), which covers the last
        few days and is regenerated every few minutes. ``Provider.METAR_CYCLE``
        adds the latest METAR reports from NOAA's hourly cycle files. If
        several providers return the same report (station, time and source),
        the first provider's report is used.
    cache : bool, optional
        Use the local cache for this call. Defaults to True. The cache is
        never used if ``config.cache_enable`` is False.

    Returns
    -------
    Observations
        Use ``.fetch()`` to get a DataFrame and ``.attribution`` for the
        required attribution.
    """
    if timezone is not None:
        pytz.timezone(timezone)  # Raises for unknown time zones

    req = ObservationsRequest(
        station=None
        if station is None
        else [station]
        if isinstance(station, str)
        else list(station),
        providers=providers or [Provider.OBSERVATIONS],
        timezone=timezone,
        multi_station=not isinstance(station, str),
    )

    with cache_service.enabled(cache):
        return data_service.fetch_observations(req)
