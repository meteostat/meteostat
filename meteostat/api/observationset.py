"""
Observations Class

A class to handle raw real-time observations. Unlike time series,
observations are not aggregated to a regular frequency: times are not
rounded (e.g. 08:50 for METAR reports) and multiple sources can report at
the same time.
"""

from copy import copy
from typing import Optional

import pandas as pd

from meteostat.api.dataset import Dataset
from meteostat.api.stations import stations
from meteostat.core.schema import schema_service
from meteostat.enumerations import Granularity, UnitSystem
from meteostat.utils.data import localize, localize_columns, squash_latest

# Observations share the parameter specs (units, validators) of hourly data
SCHEMA = Granularity.HOURLY


class Observations(Dataset):
    """
    Raw real-time observations of one or more weather stations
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
        sources: bool = False,
        clean: bool = True,
        humanize: bool = False,
        units: UnitSystem = UnitSystem.METRIC,
        location: bool = False,
    ) -> Optional[pd.DataFrame]:
        """
        Fetch the observations as a DataFrame

        Parameters
        ----------
        latest : bool, optional
            Only return the latest value of each parameter per station,
            along with its time (``<parameter>_time``). Defaults to
            False. For each parameter, the most recent hour with a value is
            used (observations are assigned to the next full hour, like in
            hourly time series). If several sources reported a value in that
            hour, the source with the highest priority wins (same priority
            order as in ``ms.hourly()``).
        sources : bool, optional
            With ``latest=True``, include the source of each value
            (``<parameter>_source``). Raw observations always include the
            source as an index level. Defaults to False.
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
            Raw observations indexed by station, time and source (the
            station level is dropped for single-station queries). With
            ``latest=True``, one row per station, indexed by station. None
            if there are no observations.
        """
        if self._df is None:
            return None

        df = copy(self._df)
        parameters = list(df.columns)

        if clean:
            df = schema_service.clean(df, SCHEMA)

        if latest:
            df = squash_latest(df, sources=sources)
            if df.empty:
                return None

        if units != UnitSystem.METRIC:
            present = [p for p in parameters if p in df.columns]
            df[present] = schema_service.convert(df[present], SCHEMA, units)

        if humanize:
            df = schema_service.humanize(df)

        if self.timezone:
            df = (
                localize_columns(df, self.timezone)
                if latest
                else localize(df, self.timezone)
            )

        if location:
            meta = stations(columns=["latitude", "longitude", "elevation"])
            df = df.join(meta, on="station")

        if not latest and not self._multi_station:
            df = df.droplevel("station")

        return df.sort_index()
