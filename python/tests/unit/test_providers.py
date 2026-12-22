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


def _make_spec(requires) -> ProviderSpec:
    return ProviderSpec(
        id=Provider.HOURLY,
        name="Test",
        granularity=Granularity.HOURLY,
        priority=Priority.NONE,
        grade=None,
        license=None,
        parameters=[Parameter.TEMP],
        start=date(2000, 1, 1),
        requires=requires,
    )


class TestRequires:
    """Test filtering of providers by the station fields they require"""

    def _filter(self, requires, station: Station) -> list:
        service = ProviderService(providers=[_make_spec(requires)])
        req = Request(
            granularity=Granularity.HOURLY,
            providers=[Provider.HOURLY],
            parameters=[Parameter.TEMP],
            station=station,
        )
        return service.filter_providers(req, station)

    def test_no_requirements(self):
        assert self._filter([], Station(id="$0001")) == [Provider.HOURLY]

    def test_missing_identifier(self):
        station = Station(id="10637", identifiers={"wmo": "10637"})
        assert self._filter(["identifiers.national"], station) == []

    def test_present_identifier(self):
        station = Station(id="10637", identifiers={"national": "01420"})
        assert self._filter(["identifiers.national"], station) == [Provider.HOURLY]

    def test_missing_coordinate(self):
        station = Station(id="$0001", latitude=50.0)
        assert self._filter(["latitude", "longitude"], station) == []

    def test_present_coordinates(self):
        station = Station(id="$0001", latitude=50.0, longitude=8.0)
        assert self._filter(["latitude", "longitude"], station) == [Provider.HOURLY]

    def test_alternatives(self):
        requires = [("identifiers.ghcnd", "identifiers.ghcn")]
        assert self._filter(requires, Station(id="1", identifiers={"ghcn": "X"})) == [
            Provider.HOURLY
        ]
        assert self._filter(requires, Station(id="1")) == []

    def test_alternatives_as_list(self):
        requires = [["identifiers.ghcnd", "identifiers.ghcn"]]
        assert _make_spec(requires).requires == [
            ("identifiers.ghcnd", "identifiers.ghcn")
        ]
        assert self._filter(requires, Station(id="1", identifiers={"ghcn": "X"})) == [
            Provider.HOURLY
        ]
        assert self._filter(requires, Station(id="1")) == []
