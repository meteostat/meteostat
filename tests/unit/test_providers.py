"""
Test ProviderService.fetch_data()

The code is licensed under the MIT license.
"""

from datetime import date

import pandas as pd

from meteostat.core.providers import ProviderService
from meteostat.enumerations import Granularity, Grade, Parameter, Priority, Provider
from meteostat.typing import ProviderSpec, Request, Station


def _make_station() -> Station:
    return Station(id="10637")


def _make_request() -> Request:
    # fetch_data() never reads req.providers, so the exact value doesn't matter here
    return Request(
        granularity=Granularity.HOURLY,
        providers=[Provider.HOURLY],
        parameters=[Parameter.TEMP],
        station=_make_station(),
    )


class TestFetchData:
    """Test fetch_data() guards against providers with no fetch module"""

    def test_returns_none_for_unknown_provider(self):
        service = ProviderService(providers=[])

        df = service.fetch_data("unknown", _make_request(), _make_station())

        assert df is None

    def test_returns_none_for_provider_without_module(self):
        provider = ProviderSpec(
            id="reanalysis",
            name="Metadata-only provider",
            granularity=Granularity.HOURLY,
            priority=Priority.LOWEST,
            grade=Grade.ANALYSIS,
            license=None,
            parameters=[Parameter.TEMP],
            start=date(1950, 1, 1),
        )
        service = ProviderService(providers=[provider])

        df = service.fetch_data("reanalysis", _make_request(), _make_station())

        assert df is None

    def test_dispatches_to_module_when_present(self):
        provider = ProviderSpec(
            id="dummy",
            name="Dummy provider",
            granularity=Granularity.HOURLY,
            priority=Priority.LOWEST,
            grade=Grade.ANALYSIS,
            license=None,
            parameters=[Parameter.TEMP],
            start=date(1950, 1, 1),
            module="tests.unit.fixtures.dummy_provider",
        )
        service = ProviderService(providers=[provider])

        df = service.fetch_data("dummy", _make_request(), _make_station())

        assert isinstance(df, pd.DataFrame)
        assert not df.empty


class TestSupportsGranularity:
    """Test which providers can be used for a request's granularity"""

    @staticmethod
    def _provider(granularity: Granularity) -> ProviderSpec:
        return ProviderSpec(
            id="test",
            name="Test",
            granularity=granularity,
            priority=Priority.NONE,
            grade=None,
            license=None,
            parameters=[Parameter.TEMP],
            start=date(2026, 1, 1),
        )

    def test_same_granularity(self):
        for granularity in Granularity:
            provider = self._provider(granularity)
            assert ProviderService.supports_granularity(provider, granularity)

    def test_hourly_providers_in_subhourly_requests(self):
        provider = self._provider(Granularity.HOURLY)
        assert ProviderService.supports_granularity(provider, Granularity.SUBHOURLY)

    def test_subhourly_providers_not_in_hourly_requests(self):
        provider = self._provider(Granularity.SUBHOURLY)
        assert not ProviderService.supports_granularity(provider, Granularity.HOURLY)

    def test_daily_providers_not_in_subhourly_requests(self):
        provider = self._provider(Granularity.DAILY)
        assert not ProviderService.supports_granularity(provider, Granularity.SUBHOURLY)
