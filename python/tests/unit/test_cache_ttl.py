"""
Test cache expiry

The code is licensed under the MIT license.
"""

import os
from time import time

import pytest

import meteostat as ms
from meteostat.enumerations import TTL
from meteostat.core.cache import cache_service


@pytest.fixture
def cached_file(tmp_path):
    """A cached file which was written 10 minutes ago"""
    path = tmp_path / "cached.json"
    path.write_text("{}")
    written = time() - 600
    os.utime(path, (written, written))
    return str(path)


@pytest.fixture(autouse=True)
def cache_ttl(monkeypatch):
    monkeypatch.setattr(ms.config, "cache_ttl", TTL.MONTH)


class TestIsStale:
    def test_shorter_ttl_applies(self, cached_file):
        # A function's own TTL is shorter than config.cache_ttl
        assert cache_service.is_stale(cached_file, 300)

    def test_within_ttl(self, cached_file):
        assert not cache_service.is_stale(cached_file, 3600)

    def test_cache_ttl_is_maximum(self, cached_file, monkeypatch):
        monkeypatch.setattr(ms.config, "cache_ttl", 300)
        assert cache_service.is_stale(cached_file, TTL.DAY)
