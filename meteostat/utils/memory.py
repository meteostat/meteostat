"""
In-memory caching

The code is licensed under the MIT license.
"""

import time
from functools import wraps
from threading import Lock
from typing import Callable, Dict, Generic, Hashable, ParamSpec, Tuple, TypeVar

P = ParamSpec("P")
T = TypeVar("T")


class Memoized(Generic[P, T]):
    """
    A function whose return values are kept in memory
    """

    def __init__(self, func: Callable[P, T], ttl: Callable[[], int]) -> None:
        self._func = func
        self._ttl = ttl
        self._values: Dict[Hashable, Tuple[float, T]] = {}
        self._lock = Lock()
        wraps(func)(self)

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> T:
        key = (args, tuple(sorted(kwargs.items())))

        with self._lock:
            entry = self._values.get(key)
            if entry is not None and time.monotonic() - entry[0] < self._ttl():
                return entry[1]

        value = self._func(*args, **kwargs)

        with self._lock:
            self._values[key] = (time.monotonic(), value)

        return value

    def clear(self) -> None:
        """
        Drop all values
        """
        with self._lock:
            self._values.clear()


def memoize(ttl: Callable[[], int]) -> Callable[[Callable[P, T]], Memoized[P, T]]:
    """
    Keep a function's return values in memory for ``ttl()`` seconds

    Used for files which cover all stations: providers are called once per
    station, but the file should only be loaded once per request. Unlike the
    file cache, this also works if ``config.cache_enable`` is False.

    Treat the return values as read-only: they are shared between calls.
    """

    def decorator(func: Callable[P, T]) -> Memoized[P, T]:
        return Memoized(func, ttl)

    return decorator
