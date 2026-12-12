"""
Test that the cache is safe to use from multiple threads

The code is licensed under the MIT license.
"""

import os
import threading
from concurrent.futures import ThreadPoolExecutor

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.core.cache import atomic_write, cache_service


@pytest.fixture(autouse=True)
def cache_dir(tmp_path, monkeypatch):
    """Use a temporary cache directory"""
    monkeypatch.setattr(ms.config, "cache_directory", str(tmp_path))
    monkeypatch.setattr(ms.config, "cache_enable", True)
    monkeypatch.setattr(ms.config, "cache_autoclean", False)
    return tmp_path


def frame(value: float) -> pd.DataFrame:
    """A DataFrame large enough to take a while to write"""
    return pd.DataFrame({"value": np.full(200_000, value)})


class TestAtomicWrite:
    """Test atomic_write()"""

    def test_writes_file(self, cache_dir):
        path = str(cache_dir / "file.json")
        with atomic_write(path, "w") as file:
            file.write("{}")
        assert open(path, encoding="utf-8").read() == "{}"
        assert os.listdir(cache_dir) == ["file.json"]

    def test_failure_keeps_previous_file(self, cache_dir):
        path = str(cache_dir / "file.json")
        with atomic_write(path, "w") as file:
            file.write("old")

        with pytest.raises(RuntimeError):
            with atomic_write(path, "w") as file:
                file.write("partial")
                raise RuntimeError

        assert open(path, encoding="utf-8").read() == "old"
        assert os.listdir(cache_dir) == ["file.json"]


class TestConcurrentAccess:
    """Readers never see partially written files"""

    def test_concurrent_read_and_write(self, cache_dir):
        path = str(cache_dir / "data.pickle")
        cache_service._write_pickle(path, frame(0))
        stop = threading.Event()
        errors: list[Exception] = []

        def writer(value: float) -> None:
            while not stop.is_set():
                cache_service._write_pickle(path, frame(value))

        def reader() -> None:
            for _ in range(50):
                try:
                    df = cache_service._read_pickle(path)
                    assert df is not None and len(df) == 200_000
                    assert df["value"].nunique() == 1
                except Exception as error:  # pylint: disable=broad-exception-caught
                    errors.append(error)

        writers = [threading.Thread(target=writer, args=(v,)) for v in (1, 2)]
        readers = [threading.Thread(target=reader) for _ in range(4)]
        for thread in writers + readers:
            thread.start()
        for thread in readers:
            thread.join()
        stop.set()
        for thread in writers:
            thread.join()

        assert errors == []
        assert [f for f in os.listdir(cache_dir) if f.startswith(".tmp-")] == []

    def test_concurrent_cached_calls(self):
        @cache_service.cache(3600, "pickle")
        def load(value: int) -> pd.DataFrame:
            return frame(value)

        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(lambda i: load(i % 2), range(64)))

        for i, df in enumerate(results):
            assert df["value"].iloc[0] == i % 2


class TestFailureHandling:
    """Cache problems never fail a call"""

    def test_corrupt_file_is_a_miss(self, cache_dir):
        calls = []

        @cache_service.cache(3600, "pickle")
        def load() -> pd.DataFrame:
            calls.append(1)
            return frame(1)

        load()
        (cache_file,) = cache_dir.iterdir()
        cache_file.write_bytes(b"truncated")

        assert load()["value"].iloc[0] == 1
        assert len(calls) == 2
        # The broken file was replaced
        assert load()["value"].iloc[0] == 1
        assert len(calls) == 2

    def test_file_removed_during_read_is_a_miss(self, mocker):
        @cache_service.cache(3600, "json")
        def load() -> dict:
            return {"value": 1}

        load()
        mocker.patch.object(cache_service, "is_stale", side_effect=FileNotFoundError)
        assert load() == {"value": 1}

    def test_write_error_returns_result(self, mocker):
        mocker.patch.object(cache_service, "_write_json", side_effect=OSError)

        @cache_service.cache(3600, "json")
        def load() -> dict:
            return {"value": 1}

        assert load() == {"value": 1}

    def test_purge_ignores_removed_files(self, cache_dir, mocker):
        (cache_dir / "old.json").write_text("{}")
        os.utime(cache_dir / "old.json", (0, 0))
        mocker.patch("os.remove", side_effect=FileNotFoundError)
        cache_service.purge(60)

    def test_purge_keeps_fresh_files(self, cache_dir):
        (cache_dir / "fresh.json").write_text("{}")
        cache_service.purge(60)
        assert (cache_dir / "fresh.json").exists()

    def test_persist_skips_unsupported_data(self, cache_dir):
        path = str(cache_dir / "data.pickle")
        cache_service.persist(path, {"value": 1}, "pickle")
        assert not os.path.exists(path)
