"""
Test caching of None return values (``cache_none``) and of missing
Meteostat data files

The code is licensed under the MIT license.
"""

from unittest.mock import MagicMock

import pandas as pd
import pytest
from requests import HTTPError, Response

import meteostat as ms
from meteostat.core.cache import cache_service
from meteostat.providers.meteostat import monthly
from meteostat.providers.meteostat.shared import not_found_as_none


@pytest.fixture(autouse=True)
def cache_directory(tmp_path, monkeypatch):
    monkeypatch.setattr(ms.config, "cache_directory", str(tmp_path))
    monkeypatch.setattr(ms.config, "cache_enable", True)
    monkeypatch.setattr(ms.config, "cache_autoclean", False)
    return tmp_path


def http_error(status: int) -> HTTPError:
    response = Response()
    response.status_code = status
    return HTTPError(response=response)


def counting(result):
    """A function returning ``result`` which counts its calls"""
    calls = MagicMock(return_value=result)

    def func(key):
        return calls(key)

    func.__module__ = f"test_cache_none_{id(calls)}"
    return func, calls


class TestCacheNone:
    def test_none_is_cached_with_cache_none(self):
        func, calls = counting(None)
        cached = cache_service.cache(3600, "pickle", cache_none=True)(func)
        assert cached("a") is None
        assert cached("a") is None
        assert calls.call_count == 1

    def test_none_is_not_cached_by_default(self):
        func, calls = counting(None)
        cached = cache_service.cache(3600, "pickle")(func)
        assert cached("a") is None
        assert cached("a") is None
        assert calls.call_count == 2

    def test_dataframes_are_still_cached(self):
        df = pd.DataFrame({"temp": [1.0]})
        func, calls = counting(df)
        cached = cache_service.cache(3600, "pickle", cache_none=True)(func)
        pd.testing.assert_frame_equal(cached("a"), df)
        pd.testing.assert_frame_equal(cached("a"), df)
        assert calls.call_count == 1

    def test_empty_file_of_earlier_versions_is_a_miss(self):
        # Earlier versions wrote None as an empty DataFrame, also after
        # transient errors: such a file must not be served as a cached None
        func, calls = counting(pd.DataFrame({"temp": [1.0]}))
        cached = cache_service.cache(3600, "pickle", cache_none=True)(func)
        uid = cache_service._func_to_uid(func, ("a",), {})
        path = cache_service.get_cache_path(uid, "pickle")
        cache_service.create_cache_dir()
        pd.DataFrame().to_pickle(path)
        assert cached("a") is not None
        assert calls.call_count == 1

    def test_ttl_zero_doesnt_cache(self):
        func, calls = counting(None)
        cached = cache_service.cache(0, "pickle", cache_none=True)(func)
        cached("a")
        cached("a")
        assert calls.call_count == 2


class TestNotFoundAsNone:
    def test_404_returns_none(self):
        func = MagicMock(side_effect=http_error(404))
        func.__name__ = "get_df"
        assert not_found_as_none(func)("10637") is None

    def test_other_http_errors_are_raised(self):
        func = MagicMock(side_effect=http_error(503))
        func.__name__ = "get_df"
        with pytest.raises(HTTPError):
            not_found_as_none(func)("10637")


class TestMeteostatProvider:
    """
    A missing data file is cached, transient errors aren't
    """

    def test_missing_file_is_cached(self, mocker):
        read = mocker.patch(
            "meteostat.providers.meteostat.monthly.read_csv_gz",
            side_effect=http_error(404),
        )
        assert monthly.get_df("XXXXX") is None
        assert monthly.get_df("XXXXX") is None
        assert read.call_count == 1

    def test_transient_error_is_not_cached(self, mocker):
        read = mocker.patch(
            "meteostat.providers.meteostat.monthly.read_csv_gz",
            side_effect=http_error(503),
        )
        assert monthly.get_df("YYYYY") is None
        assert monthly.get_df("YYYYY") is None
        assert read.call_count == 2

    def test_network_error_is_not_cached(self, mocker):
        read = mocker.patch(
            "meteostat.providers.meteostat.monthly.read_csv_gz",
            side_effect=ConnectionError("timeout"),
        )
        assert monthly.get_df("ZZZZZ") is None
        assert monthly.get_df("ZZZZZ") is None
        assert read.call_count == 2
