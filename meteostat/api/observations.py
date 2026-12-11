"""
Observations Module

Provides the observations() function and the Observations class for
accessing raw real-time observations. Unlike time series, observations are
not aggregated to a regular frequency: times are not rounded (e.g. 08:50 for
METAR reports) and multiple sources can report at the same time.
"""

from copy import copy
from datetime import datetime, timedelta
from datetime import timezone as dt_timezone
from typing import List, Optional, Union

import pandas as pd
import pytz

from meteostat.api.dataset import Dataset
from meteostat.api.stations import stations
from meteostat.core.cache import cache_service
from meteostat.core.data import data_service
from meteostat.core.network import use_user_agent
from meteostat.core.schema import schema_service
from meteostat.enumerations import Granularity, Parameter, Provider, UnitSystem
from meteostat.typing import ObservationsRequest
from meteostat.utils.data import localize, squash_latest
from meteostat.utils.parsers import parse_station_ids

# Observations share the parameter specs (units, validators) of hourly data
SCHEMA = Granularity.HOURLY


class Observations(Dataset):
    """
    Raw real-time observations of one or more weather stations

    The data is loaded when the object is created by ``ms.observations()``.
    ``fetch()`` returns it as a DataFrame without sending new requests.
    """

    timezone: Optional[str] = None

    def __init__(
        self,
        df: Optional[pd.DataFrame],
        multi_station: bool = True,
        timezone: Optional[str] = None,
    ):
        self._multi_station = multi_station
        self.timezone = timezone
        if df is not None and not df.empty:
            self._df = df

    def __str__(self) -> str:
        return self._df.__str__() if self._df is not None else "Empty observations"

    def fetch(
        self,
        latest: bool = False,
        clean: bool = True,
        humanize: bool = False,
        units: UnitSystem = UnitSystem.METRIC,
        location: bool = False,
    ) -> Optional[pd.DataFrame]:
        """
        Fetch the observations as a DataFrame

        Returns the observations loaded by ``ms.observations()``, shaped by
        the options below. No new requests are sent, so ``fetch()`` can be
        called repeatedly with different options.

        Parameters
        ----------
        latest : bool, optional
            Only return the latest value of each parameter per station.
            Defaults to False. For each parameter, the most recent hour with
            a value is used (observations are assigned to the next full
            hour, like in hourly time series). If several sources reported a
            value in that hour, the source with the highest priority wins
            (same priority order as in ``ms.hourly()``). Only the rows
            holding a latest value are returned, and each value stays in the
            row of its time and source, so a station can have several rows.
            Use ``df.groupby(level="station").first()`` to get one row per
            station without times and sources.
        clean : bool, optional
            Remove invalid values according to the schema (before selecting
            the latest values). Defaults to True.
        humanize : bool, optional
            Convert wind direction and condition codes to human-readable
            values. Defaults to False.
        units : UnitSystem, optional
            The unit system to use for the DataFrame. Defaults to metric units.
        location : bool, optional
            Include the stations' latitude, longitude and elevation.
            Defaults to False.

        Times are in the time zone of the query (see ``ms.observations()``).

        Returns
        -------
        pd.DataFrame or None
            Observations indexed by station, time and source (the station
            level is dropped for single-station queries). None if there are
            no observations.
        """
        if self._df is None:
            return None

        df = copy(self._df)
        parameters = list(df.columns)

        if clean:
            df = schema_service.clean(df, SCHEMA)

        if latest:
            df = squash_latest(df)
            if df.empty:
                return None

        if units != UnitSystem.METRIC:
            present = [p for p in parameters if p in df.columns]
            df[present] = schema_service.convert(df[present], SCHEMA, units)

        if humanize:
            df = schema_service.humanize(df)

        if self.timezone:
            df = localize(df, self.timezone)

        if location:
            meta = stations(columns=["latitude", "longitude", "elevation"])
            df = df.join(meta, on="station")

        if not self._multi_station:
            df = df.droplevel("station")

        return df.sort_index()


def _utcnow() -> datetime:
    """
    Current time in UTC (naive, like the observation times)
    """
    return datetime.now(dt_timezone.utc).replace(tzinfo=None)


def observations(
    station: Optional[Union[str, List[str]]] = None,
    timezone: Optional[str] = None,
    parameters: Optional[List[Parameter]] = None,
    providers: Optional[List[Provider]] = None,
    max_age: Optional[Union[int, timedelta]] = None,
    cache: bool = True,
    user_agent: Optional[str] = None,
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
    parameters : list of Parameter, optional
        The parameters to include (like in ``ms.hourly()``). Reports
        without a value for any of them are left out, also from
        ``.attribution``. Defaults to all parameters the providers return.
    providers : list of Provider, optional
        The observation providers to use. Defaults to Meteostat's real-time
        observations file (``Provider.OBSERVATIONS``), which covers the last
        few days and is regenerated every few minutes. ``Provider.METAR_CYCLE``
        adds the latest METAR reports from NOAA's hourly cycle files. If
        several providers return the same report (station, time and source),
        the first provider's report is used.
    max_age : int or timedelta, optional
        Only include observations up to this age (in seconds, if an int),
        e.g. ``timedelta(hours=3)``. With ``fetch(latest=True)``, parameters
        without a value in this period are left out. Defaults to all
        observations the providers return.
    cache : bool, optional
        Use the local cache for this call. Defaults to True. The cache is
        never used if ``config.cache_enable`` is False.
    user_agent : str, optional
        User-Agent sent with this call's HTTP requests to identify your
        application. Defaults to ``config.user_agent``.

    Returns
    -------
    Observations
        Use ``.fetch()`` to get a DataFrame and ``.attribution`` for the
        required attribution.
    """
    if timezone is not None:
        pytz.timezone(timezone)  # Raises for unknown time zones

    if isinstance(max_age, int):
        max_age = timedelta(seconds=max_age)
    if max_age is not None and max_age <= timedelta(0):
        raise ValueError("max_age must be positive")

    req = ObservationsRequest(
        station=parse_station_ids(station),
        providers=providers or [Provider.OBSERVATIONS],
        parameters=parameters,
        timezone=timezone,
        multi_station=not isinstance(station, str),
    )

    with cache_service.enabled(cache), use_user_agent(user_agent):
        df = data_service.fetch_observations(req)

    if df is not None and max_age is not None:
        cutoff = _utcnow() - max_age
        df = df[df.index.get_level_values("time") >= cutoff]

    return Observations(df, multi_station=req.multi_station, timezone=req.timezone)
