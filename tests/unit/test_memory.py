"""
Test the in-memory cache

The code is licensed under the MIT license.
"""

from unittest.mock import patch

from meteostat.utils import memory
from meteostat.utils.memory import memoize


def test_memoize():
    calls = []

    @memoize(lambda: 60)
    def func(value: int) -> int:
        calls.append(value)
        return value * 2

    assert func(1) == 2
    assert func(1) == 2
    assert func(2) == 4
    assert calls == [1, 2]

    func.clear()
    assert func(1) == 2
    assert calls == [1, 2, 1]


def test_memoize_ttl():
    calls = []

    @memoize(lambda: 60)
    def func() -> int:
        calls.append(None)
        return len(calls)

    with patch.object(memory.time, "monotonic", return_value=0):
        assert func() == 1
    with patch.object(memory.time, "monotonic", return_value=59):
        assert func() == 1
    with patch.object(memory.time, "monotonic", return_value=61):
        assert func() == 2
