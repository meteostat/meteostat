"""
Data Service

The Data Service is responsible for fetching meteorological data from
different providers and merging it into a single time series.
"""

from datetime import date, datetime
from typing import List, Optional, Union, cast

import numpy as np
import pandas as pd

from meteostat.api.config import config
from meteostat.api.timeseries import TimeSeries
from meteostat.core.logger import logger
from meteostat.core.parameters import parameter_service
from meteostat.core.providers import provider_service
from meteostat.core.schema import schema_service
from meteostat.enumerations import Granularity, Parameter, Provider
from meteostat.typing import Station, Request
from meteostat.utils.conversions import temp_rhum_to_dwpt
from meteostat.utils.data import safe_concat, squash_df, stations_to_df
from meteostat.utils.guards import request_size_guard

# Meteostat's hourly data has no dew points: they're calculated on request
DEW_POINT_PROVIDERS = {Provider.HOURLY, Provider.OBSERVATIONS}


class DataService:
    """
    Data Service
    """

    @staticmethod
    def _add_source(df: pd.DataFrame, provider_id: str) -> pd.DataFrame:
        """
        Add source column to DataFrame
        """
        if "source" not in df.index.names:
            df["source"] = provider_id
            df = df.set_index(["source"], append=True)

        return df

    @staticmethod
    def filter_time(
        df: pd.DataFrame,
        start: Union[datetime, None] = None,
        end: Union[datetime, None] = None,
    ) -> pd.DataFrame:
        """
        Filter time series data based on start and end date

        Both dates are inclusive. A missing date leaves that side open.
        """

        # Return DataFrame as is if there is nothing to filter
        if df.empty or (start is None and end is None):
            return df

        # Get time index
        time = df.index.get_level_values("time")

        def _mask(
            first: Union[date, None], last: Union[date, None]
        ) -> Union[np.ndarray, bool]:
            after = True if first is None else time >= first
            before = True if last is None else time <= last
            return after & before

        # Filter & return
        try:
            return df.loc[_mask(start, end)]
        except TypeError:
            return df.loc[_mask(start and start.date(), end and end.date())]

    @staticmethod
    def combine_duplicates(df: pd.DataFrame) -> pd.DataFrame:
        """
        Combine rows of the same station, time and source

        Different providers can return data of the same source and time (e.g.
        Meteostat's validated hourly data and its real-time observations).
        Values of providers listed first take precedence; missing values are
        taken from providers listed later.
        """
        if not df.index.has_duplicates:
            return df

        return df.groupby(level=list(df.index.names), sort=False).first()

    @staticmethod
    def calculate_dew_point(fragments: List[pd.DataFrame]) -> Optional[pd.DataFrame]:
        """
        Calculate the dew point from a station's temperature and humidity

        Uses the values with the highest priority of all providers, which are
        also the ones TimeSeries.fetch() returns. If they're from different
        sources, the dew point has both sources.
        """
        temp, rhum, dwpt = Parameter.TEMP, Parameter.RHUM, Parameter.DWPT
        df = safe_concat(
            [df[df.columns.intersection([temp, rhum])] for df in fragments]
        )
        if df is None or not {temp, rhum} <= set(df.columns):
            return None

        df = squash_df(DataService.combine_duplicates(df), sources=True)
        # Only from values which TimeSeries.fetch() doesn't reject as invalid
        values = schema_service.format(df[[temp, rhum]], Granularity.HOURLY)
        valid = schema_service.clean(values, Granularity.HOURLY).notna().all(axis=1)
        df = df[valid].copy()
        df[dwpt] = temp_rhum_to_dwpt(df[temp], df[rhum])
        df = df.dropna(subset=[dwpt])
        first, second = df[f"{temp}_source"], df[f"{rhum}_source"]
        df["source"] = first.where(first == second, first + " " + second)
        return df.set_index("source", append=True)[[dwpt]]

    @staticmethod
    def concat_fragments(
        fragments: List[pd.DataFrame],
        parameters: List[Parameter],
    ) -> pd.DataFrame:
        """
        Concatenate multiple fragments into a single DataFrame
        """
        try:
            cleaned = [
                df.dropna(how="all", axis=1) if not df.empty else None
                for df in fragments
            ]
            df = safe_concat(cleaned)
            if df is None:
                return pd.DataFrame()
            df = schema_service.fill(df, parameters)
            df = schema_service.purge(df, parameters)
            return DataService.combine_duplicates(df)
        except ValueError:
            return pd.DataFrame()

    def _fetch_provider_data(
        self, req: Request, station: Station, provider: Provider
    ) -> Optional[pd.DataFrame]:
        """
        Fetch data for a single weather station and provider
        """
        try:
            # Fetch DataFrame for current provider
            df = provider_service.fetch_data(provider, req, station)

            # Continue if no data was returned
            if df is None:
                return None

            # Add current station ID to DataFrame
            df = pd.concat([df], keys=[station.id], names=["station"])

            # Add source index column to DataFrame
            df = self._add_source(df, provider)

            # Drop model data from providers which merge several sources
            if req.model is False:
                sources = df.index.get_level_values("source")
                df = df[~provider_service.model_mask(sources)]

            # Filter DataFrame for requested parameters and time range
            df = self.filter_time(df, req.start, req.end)

            # Drop empty rows
            df = df.dropna(how="all")

            return df

        except Exception:
            logger.error(
                'Could not fetch data for provider "%s"',
                provider,
                exc_info=True,
            )

    def _fetch_station_data(self, req: Request, station: Station) -> List[pd.DataFrame]:
        """
        Fetch data for a single weather station
        """
        fragments = []
        calculate_dew_point = False

        filtered_providers = provider_service.filter_providers(req, station)

        for provider in filtered_providers:
            df = self._fetch_provider_data(req, station, provider)

            # Continue if no data was returned
            if df is None:
                continue

            fragments.append(df)

            if provider in DEW_POINT_PROVIDERS:
                calculate_dew_point = Parameter.DWPT in req.parameters

        # Reported dew points of the same source take precedence
        if calculate_dew_point:
            dew_point = self.calculate_dew_point(fragments)
            if dew_point is not None:
                fragments.append(dew_point)

        return fragments

    def fetch(
        self,
        req: Request,
    ) -> TimeSeries:
        """
        Load meteorological time series data from different providers
        """
        # Guard request
        request_size_guard(req)

        # Convert stations to list if single Station
        stations: List[Station] = (
            cast(List[Station], req.station)
            if isinstance(req.station, list)
            else [req.station]
        )

        logger.debug(
            "%s time series requested for %s station(s)", req.granularity, len(stations)
        )

        # Resolve whether to include model data
        if req.model is None:
            req.model = config.include_model_data

        # Filter parameters
        req.parameters = parameter_service.filter_parameters(
            req.granularity, req.parameters
        )

        fragments = []

        # Go through all weather stations
        for station in stations:
            station_fragments = self._fetch_station_data(req, station)

            if station_fragments:
                fragments.extend(station_fragments)

        # Merge data in a single DataFrame
        if fragments:
            df = self.concat_fragments(fragments, req.parameters)
        else:
            df = pd.DataFrame()

        # Set data types
        df = schema_service.format(df, req.granularity)

        # Create time series
        ts = TimeSeries(
            req.granularity,
            stations_to_df(stations),
            df,
            req.start,
            req.end,
            req.timezone,
            multi_station=isinstance(req.station, list),
        )

        # Return time series
        return ts


data_service = DataService()
