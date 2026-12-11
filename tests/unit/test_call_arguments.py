"""
Test the per-call "cache" and "model" arguments

The code is licensed under the MIT license.
"""

import threading
from datetime import datetime

import pandas as pd
import pytest

import meteostat as ms
from meteostat.core import cache as cache_module
from meteostat.core.cache import cache_service
from meteostat.typing import ProviderRequest, Station


def cache_active() -> bool:
    """Whether the per-call cache switch is on in the current context"""
    return cache_module._cache_enabled.get()


@pytest.fixture
def cached_func(mocker):
    """A cached function plus a spy on the cache lookup"""
    from_func = mocker.spy(cache_service, "from_func")
    mocker.patch.object(ms.config, "cache_enable", True)
    mocker.patch.object(ms.config, "cache_autoclean", False)

    @cache_service.cache(0, "json")  # TTL 0: never read or write files
    def func() -> dict:
        return {"value": 1}

    return func, from_func


class TestCacheSwitch:
    """Test cache_service.enabled()"""

    def test_enabled_by_default(self, cached_func):
        func, from_func = cached_func
        assert func() == {"value": 1}
        assert from_func.call_count == 1

    def test_disabled_bypasses_cache(self, cached_func):
        func, from_func = cached_func
        with cache_service.enabled(False):
            assert func() == {"value": 1}
        assert from_func.call_count == 0

    def test_restored_after_context(self):
        with cache_service.enabled(False):
            assert cache_active() is False
        assert cache_active() is True

    def test_nested_call_cannot_re_enable(self):
        with cache_service.enabled(False):
            with cache_service.enabled(True):
                assert cache_active() is False

    def test_global_switch_wins(self, cached_func, mocker):
        func, from_func = cached_func
        mocker.patch.object(ms.config, "cache_enable", False)
        func()
        assert from_func.call_count == 0

    def test_thread_local(self):
        seen = []
        with cache_service.enabled(False):
            thread = threading.Thread(target=lambda: seen.append(cache_active()))
            thread.start()
            thread.join()
        assert seen == [True]


class TestTimeSeriesArguments:
    """Test cache= and model= on time series functions"""

    @pytest.fixture
    def provider(self, mocker):
        """Mock the hourly provider and record what it sees"""
        seen = {}

        def fetch(req: ProviderRequest):
            seen["model"] = req.model
            seen["cache"] = cache_active()
            return None

        mocker.patch("meteostat.providers.meteostat.hourly.fetch", side_effect=fetch)
        return seen

    def test_defaults(self, provider):
        ms.hourly(Station(id="10637"), datetime(2024, 1, 1), datetime(2024, 1, 2))
        assert provider == {"model": True, "cache": True}

    def test_cache_false(self, provider):
        ms.hourly(
            Station(id="10637"),
            datetime(2024, 1, 1),
            datetime(2024, 1, 2),
            cache=False,
        )
        assert provider["cache"] is False
        assert cache_active() is True

    def test_model_false(self, provider):
        ms.hourly(
            Station(id="10637"),
            datetime(2024, 1, 1),
            datetime(2024, 1, 2),
            model=False,
        )
        assert provider["model"] is False

    def test_normals_passes_arguments(self, mocker):
        monthly = mocker.patch(
            "meteostat.api.normals.monthly",
            return_value=mocker.MagicMock(fetch=lambda **_: None),
        )
        ms.normals(Station(id="10637"), model=False, cache=False)
        assert monthly.call_args.kwargs["model"] is False
        assert monthly.call_args.kwargs["cache"] is False


class TestFilterModelData:
    """Test that model data is removed based on the request"""

    @pytest.fixture
    def fetch(self):
        from meteostat.providers.meteostat.shared import filter_model_data

        df = pd.DataFrame(
            {"temp": [1.0, 2.0]},
            index=pd.MultiIndex.from_tuples(
                [
                    (pd.Timestamp("2024-01-01"), "dwd_hourly"),
                    (pd.Timestamp("2024-01-01"), "dwd_mosmix"),
                ],
                names=["time", "source"],
            ),
        )

        @filter_model_data
        def fetch(req: ProviderRequest):
            return df

        return fetch

    @staticmethod
    def request(model: bool) -> ProviderRequest:
        return ProviderRequest(
            station=Station(id="10637"),
            parameters=[],
            start=None,
            end=None,
            model=model,
        )

    def test_included(self, fetch):
        assert len(fetch(self.request(True))) == 2

    def test_excluded_per_call(self, fetch):
        result = fetch(self.request(False))
        assert list(result.index.get_level_values("source")) == ["dwd_hourly"]

    def test_excluded_by_config(self, fetch, mocker):
        mocker.patch.object(ms.config, "include_model_data", False)
        assert len(fetch(self.request(True))) == 1


class TestMetaDataArguments:
    """Test cache= on meta data functions"""

    def test_station(self, mocker):
        seen = []

        def read_parquet(_url):
            seen.append(cache_active())
            return pd.DataFrame(
                columns=pd.Index(
                    ["name", "country", "region", "latitude", "longitude"]
                    + ["elevation", "timezone", "identifiers_wmo"]
                ),
                index=pd.Index([], name="id"),
            )

        mocker.patch("meteostat.api.stations._read_parquet", side_effect=read_parquet)
        ms.station("10637", cache=False)
        assert seen == [False]

    def test_stations(self, mocker):
        seen = []

        def read_parquet(_url):
            seen.append(cache_active())
            return pd.DataFrame()

        mocker.patch("meteostat.api.stations._read_parquet", side_effect=read_parquet)
        ms.stations(cache=False)
        assert seen == [False]

    def test_nearby(self, mocker):
        stations = mocker.patch(
            "meteostat.api.nearby.stations",
            return_value=pd.DataFrame(
                columns=pd.Index(["latitude", "longitude"]), dtype="float64"
            ),
        )
        ms.nearby(ms.Point(50, 8), cache=False)
        assert stations.call_args.kwargs["cache"] is False
