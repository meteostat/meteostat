"""
TimeSeries Class

A class to handle meteorological time series data.
"""

from copy import copy
from datetime import datetime
from itertools import chain
from math import floor
from statistics import mean
from typing import List, Optional

import pandas as pd

from meteostat.core.parameters import parameter_service
from meteostat.core.validator import Validator
from meteostat.core.providers import provider_service
from meteostat.core.schema import schema_service
from meteostat.enumerations import Parameter, Granularity, UnitSystem
from meteostat.typing import License
from meteostat.utils.data import fill_df, localize, squash_df


class TimeSeries:
    """
    TimeSeries class which provides features which are
    used across all granularities
    """

    granularity: Granularity
    stations: pd.DataFrame
    start: Optional[datetime] = None
    end: Optional[datetime] = None
    timezone: Optional[str] = None

    _df: Optional[pd.DataFrame] = None
    _multi_station: bool = False

    def __init__(
        self,
        granularity: Granularity,
        stations: pd.DataFrame,
        df: Optional[pd.DataFrame],
        start: Optional[datetime] = None,
        end: Optional[datetime] = None,
        timezone: Optional[str] = None,
        multi_station: bool = False,
    ) -> None:
        self.granularity = granularity
        self.stations = stations
        self.timezone = timezone
        self._multi_station = multi_station

        # Always preserve start/end if provided
        self.start = start
        self.end = end

        if df is not None and not df.empty:
            self._df = df
            # Fall back to DataFrame bounds only if start/end weren't provided
            if self.start is None:
                self.start = df.index.get_level_values("time").min()
            if self.end is None:
                self.end = df.index.get_level_values("time").max()

    def __len__(self) -> int:
        """
        Return number of rows in DataFrame
        """
        return len(self._df) if self._df is not None else 0

    def __str__(self) -> str:
        """
        Return a stringified version of the DataFrame
        """
        return self._df.__str__() if self._df is not None else "Empty time series"

    @property
    def _target_length(self) -> int:
        """
        Expected number of non-NaN values
        """
        if self.start is None or self.end is None:
            return 0

        if self.granularity is Granularity.MONTHLY:
            # Monthly rows sit at midnight on the first of each month, so count
            # those timestamps; date_range would keep the start's time of day
            start = pd.Timestamp(self.start)
            months = pd.date_range(start=start.normalize(), end=self.end, freq="MS")
            return len(months[months >= start]) * len(self.stations)

        if self.granularity is Granularity.ANNUAL:
            # Annual rows sit at midnight on January 1st (see above)
            start = pd.Timestamp(self.start)
            years = pd.date_range(start=start.normalize(), end=self.end, freq="YS")
            return len(years[years >= start]) * len(self.stations)

        diff = self.end - self.start

        return (
            diff.days + 1
            if self.granularity is Granularity.DAILY
            else floor(diff.total_seconds() / 3600) + 1
        ) * len(self.stations)

    @property
    def parameters(self) -> List[Parameter]:
        """
        Get parameters
        """
        return self._df.columns.to_list() if self._df is not None else []

    @property
    def freq(self) -> Optional[str]:
        """
        The time series frequency.

        Returns a Pandas offset alias string (e.g. "1h", "1D", "1M") or
        `None` for granularities where a regular frequency does not apply
        (e.g. normals).
        """
        if self.granularity is Granularity.HOURLY:
            return "1h"

        if self.granularity is Granularity.DAILY:
            return "1D"

        if self.granularity is Granularity.MONTHLY:
            return "1MS"

        if self.granularity is Granularity.ANNUAL:
            return "1YS"

        # Normals (climatological normals) do not have a regular time
        # frequency in the same sense as timeseries data.
        if self.granularity is Granularity.NORMALS:
            return None

        return None

    @property
    def empty(self) -> bool:
        """
        Is the time series empty?
        """
        return True if self._df is None else self._df.empty

    @property
    def providers(self) -> List[str]:
        """
        Get included providers
        """
        if self._df is None:
            return []
        providers: List[str] = (
            self._df.index.get_level_values("source").unique().to_list()
        )
        return list(
            set(chain.from_iterable([provider.split(" ") for provider in providers]))
        )

    @property
    def licenses(self) -> List[License]:
        """
        Get licenses
        """
        providers = [
            provider
            for provider_id in self.providers
            if (provider := provider_service.get_provider(provider_id)) is not None
        ]

        return [
            provider.license for provider in providers if provider.license is not None
        ]

    @property
    def attribution(self) -> str:
        """
        Attribution string
        """
        attributions = [
            "Meteostat",
            *set(
                [
                    license.attribution
                    for license in self.licenses
                    if license.attribution
                ]
            ),
        ]

        return ", ".join(attributions)

    @property
    def commercial(self) -> bool:
        """
        Is commercial use allowed?
        """
        return all(license.commercial for license in self.licenses)

    def fetch(
        self,
        squash: bool = True,
        fill: bool = False,
        sources: bool = False,
        location: bool = False,
        clean: bool = True,
        humanize: bool = False,
        units: UnitSystem = UnitSystem.METRIC,
    ) -> Optional[pd.DataFrame]:
        """
        Fetch the time series data as a DataFrame.

        Parameters
        ----------
        squash : bool, optional
            Whether to squash the DataFrame by source. Defaults to True.
        fill : bool, optional
            Whether to fill missing rows in the DataFrame. Defaults to False.
        sources : bool, optional
            Whether to include source information in the DataFrame. Defaults to False.
        location : bool, optional
            Whether to include location information (latitude, longitude, elevation)
            in the DataFrame. Defaults to False.
        clean : bool, optional
            Whether to clean the DataFrame according to the schema. Defaults to True.
        humanize : bool, optional
            Whether to convert wind direction and condition codes to human-readable values. Defaults to False.
        units : UnitSystem, optional
            The unit system to use for the DataFrame. Defaults to metric units.

        Returns
        -------
        pd.DataFrame or None
            The time series data as a DataFrame, or None if no data is available.
        """
        df = copy(self._df)

        if df is None:
            return None

        if squash:
            df = squash_df(df, sources=sources)

        if clean:
            df = schema_service.clean(df, self.granularity)

        if (
            fill
            and self.start is not None
            and self.end is not None
            and self.freq is not None
        ):
            df = fill_df(df, self.start, self.end, self.freq)

        if self.timezone:
            df = localize(df, self.timezone)

        if location:
            df = df.join(
                self.stations[["latitude", "longitude", "elevation"]], on="station"
            )

        if humanize:
            df = schema_service.humanize(df)

        if units != UnitSystem.METRIC:
            df = schema_service.convert(df, self.granularity, units)

        # Remove station index level if not a multi-station query
        if not self._multi_station and "station" in df.index.names:
            df = df.droplevel("station")

        return df.sort_index()

    def count(self, parameter: Optional[Parameter | str] = None) -> int:
        """
        Get number of non-NaN values for a specific parameter.
        If no parameter is specified, it returns the count for the entire DataFrame.

        Parameters
        ----------
        parameter : Parameter or str
            The parameter to count non-NaN values for. If None, counts for the entire DataFrame.

        Returns
        -------
        int
            The count of non-NaN values for the specified parameter or the entire DataFrame.
        """
        if self._df is None:
            return 0

        if parameter is None:
            return self._df.count().max()

        return self._df[
            parameter if isinstance(parameter, Parameter) else parameter
        ].count()

    def completeness(
        self, parameter: Optional[Parameter | str] = None
    ) -> Optional[float]:
        """
        Get completeness for a specific parameter or the entire DataFrame.

        Monthly completeness counts month-start timestamps within the requested
        time range for each station, rather than hours or days.

        Parameters
        ----------
        parameter : Parameter or str, optional
            The parameter to calculate completeness for.
            If None, calculates for the entire DataFrame.

        Returns
        -------
        float or None
            The completeness ratio for the specified parameter or the entire DataFrame.
            Returns None if completeness cannot be determined (e.g., missing end date).
            Returns 0.0 if no data but dates are defined.
            Returns 1 if complete, or a value between 0 and 1 otherwise.
        """
        # Cannot determine completeness without start/end dates
        if self.start is None or self.end is None:
            return None

        # Guard against division by zero
        target_length = self._target_length
        if target_length == 0:
            return None

        df = self.fetch(clean=False)

        # No data but dates are defined = 0% complete
        if df is None:
            return 0.0

        if parameter:
            # Count the squashed frame fetch() returns, not the raw data:
            # the same timestamp may be present once per source, and
            # counting every source row would report completeness above 1.
            # Skip cleaning so values that fail validation still count
            return round(
                df[parameter].count() / target_length,
                2,
            )

        # Handle case where df has no columns
        if len(df.columns) == 0:
            return None

        completeness_values = [self.completeness(p) for p in df.columns]
        # Filter out None values before calculating mean
        valid_values: list[float] = [v for v in completeness_values if v is not None]
        if not valid_values:
            return None

        return round(mean(valid_values), 2)

    def validate(self) -> bool:
        """
        Does the time series pass all validations?
        """
        df = self.fetch(fill=True, clean=False)

        if df is None:
            return True

        for col in df:
            parameter = parameter_service.get_parameter(col, self.granularity)
            if parameter is None or not hasattr(parameter, "validators"):
                continue
            for validator in parameter.validators:
                if isinstance(validator, Validator):
                    if validator.ignore_na:
                        # Missing values are not invalid values: only test
                        # the rows which actually carry a value, like
                        # schema cleaning does. Otherwise any gap (including
                        # the rows fill=True adds) fails validation.
                        present = df[col].notna()
                        test = validator.test(df.loc[present, col], df[present], col)
                    else:
                        test = validator.test(df[col], df, col)
                else:
                    test = validator(df[col], df, col)

                if isinstance(test, bool):
                    if not test:
                        return False
                elif not test.all():
                    return False

        return True
