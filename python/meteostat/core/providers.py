"""
Provider Service

The Provider Service provides methods to interact with data providers.
"""

from datetime import date, datetime
from importlib import import_module
from statistics import fmean
from typing import List, Optional, TypeGuard

import numpy as np
import pandas as pd

from meteostat.core.logger import logger
from meteostat.enumerations import Grade, Granularity, Priority, Provider
from meteostat.providers.index import DEFAULT_PROVIDERS
from meteostat.typing import (
    ProviderRequest,
    ProviderSpec,
    Station,
    Request,
)


# Grades of model data, which can be excluded with model=False
MODEL_GRADES = (Grade.FORECAST, Grade.ANALYSIS)


def _as_datetime(value: Optional[date]) -> Optional[datetime]:
    return datetime.combine(value, datetime.min.time()) if value else None


def _has_field(station: Station, path: str) -> bool:
    """
    Check if a station has a value for a field path (e.g. "identifiers.wmo")
    """
    if path.startswith("identifiers."):
        return bool(station.identifiers.get(path.split(".", 1)[1]))
    return getattr(station, path, None) is not None


def meets_requirements(provider: ProviderSpec, station: Station) -> bool:
    """
    Check if a station has all fields a provider requires
    """
    return all(
        any(_has_field(station, path) for path in requirement)
        if isinstance(requirement, tuple)
        else _has_field(station, requirement)
        for requirement in provider.requires
    )


class ProviderService:
    """
    Provider Service
    """

    _providers: List[ProviderSpec]

    def __init__(self, providers: List[ProviderSpec]) -> None:
        self._providers = providers

    @property
    def providers(self) -> List[ProviderSpec]:
        """
        Get supported providers
        """
        return self._providers

    def register(self, provider: ProviderSpec) -> None:
        """
        Register a provider
        """
        self._providers.append(provider)

    def get_provider(self, provider_id: Provider | str) -> Optional[ProviderSpec]:
        """
        Get provider by ID
        """
        return next(
            (provider for provider in self._providers if provider.id == provider_id),
            None,
        )

    def _get_provider_priority(self, provider_id: Provider | str) -> int:
        """
        Get priority of a provider by its ID
        """
        baselines = {
            Granularity.HOURLY: 0,
            Granularity.DAILY: 100,
            Granularity.MONTHLY: 200,
            Granularity.NORMALS: 300,
            Granularity.ANNUAL: 400,
        }

        provider = self.get_provider(provider_id)

        if not provider:
            return Priority.NONE

        baseline = baselines[provider.granularity]

        return int(provider.priority + baseline)

    def get_source_priority(self, source: str) -> float:
        """
        Get priority of a source string
        """
        provider_ids = source.split(" ")

        if len(provider_ids) == 1:
            return self._get_provider_priority(provider_ids[0])

        priorities = [
            self._get_provider_priority(provider) for provider in provider_ids
        ]

        return fmean(priorities)

    def model_mask(self, sources: pd.Index) -> np.ndarray:
        """
        Get a boolean array which marks model data in an index of sources

        Each distinct source is checked only once.
        """
        model_sources = [
            source for source in sources.unique() if self.is_model_source(source)
        ]
        return np.asarray(sources.isin(model_sources), dtype=bool)

    def is_model_source(self, source: str) -> bool:
        """
        Check if a source string includes model data

        Model data is data of forecast or (re)analysis grade (e.g. DWD
        MOSMIX, ERA5). A combined source (e.g. "dwd_hourly dwd_mosmix")
        includes model data if any of its providers does.
        """
        for provider_id in source.split(" "):
            provider = self.get_provider(provider_id)
            if provider is not None and provider.grade in MODEL_GRADES:
                return True
        return False

    def filter_providers(self, query: Request, station: Station) -> List[Provider]:
        """
        Get a filtered list of providers
        """

        def _filter(provider_id: Provider) -> TypeGuard[Provider]:
            provider = self.get_provider(provider_id)

            if provider is None:
                return False

            # Filter out model data providers if model data is excluded
            if query.model is False and provider.grade in MODEL_GRADES:
                logger.info(
                    "Skipping provider '%s' as model data is excluded", provider_id
                )
                return False

            # Filter out providers with diverging granularities
            if provider.granularity is not query.granularity:
                logger.error(
                    "Provider '%s' does not support granularity '%s'",
                    provider_id,
                    query.granularity,
                )
                return False

            # Filter out providers with no overlap in parameters
            if set(provider.parameters).isdisjoint(query.parameters):
                logger.info(
                    "Provider '%s' does not support any requested parameter",
                    provider_id,
                )
                return False

            # Filter out providers which do not serve the station's country
            if provider.countries and station.country not in provider.countries:
                logger.info(
                    "Skipping provider '%s' as it does not serve the station's country ('%s')",
                    provider_id,
                    station.country,
                )
                return False

            # Filter out providers which need station fields the station lacks
            if not meets_requirements(provider, station):
                logger.info(
                    "Skipping provider '%s' as the station lacks required fields (%s)",
                    provider_id,
                    provider.requires,
                )
                return False

            # Filter out providers which stopped providing data before the request's start date
            if query.end and query.end < datetime.combine(
                provider.start, datetime.min.time()
            ):
                logger.info(
                    "Skipping provider '%s' as it stopped providing data before request start",
                    provider_id,
                )
                return False

            # Filter out providers which only started providing data after the request's end date
            if (
                provider.end is not None
                and query.start is not None
                and query.start > datetime.combine(provider.end, datetime.max.time())
            ):
                logger.info(
                    "Skipping provider '%s' as it only started providing data after request end",
                    provider_id,
                )
                return False

            return True

        return list(filter(_filter, query.providers))

    def fetch_data(
        self, provider_id: Provider | str, req: Request, station: Station
    ) -> Optional[pd.DataFrame]:
        """
        Fetch data from a given provider
        """
        provider = self.get_provider(provider_id)

        if not provider:
            return None

        if not provider.module:
            logger.info("Skipping provider '%s' as it has no fetch module", provider_id)
            return None

        query = ProviderRequest(
            station=station,
            start=req.start or _as_datetime(provider.start),
            end=req.end or _as_datetime(provider.end) or datetime.now(),
            parameters=req.parameters,
            model=req.model,
        )

        module = import_module(provider.module)
        df = module.fetch(query)

        return df


provider_service = ProviderService(providers=DEFAULT_PROVIDERS)
