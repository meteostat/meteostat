"""
Cache Service

The Cache Service provides utilities for caching data on the local file system.
"""

from contextlib import contextmanager, suppress
from functools import wraps
from hashlib import md5
import json
import os
import tempfile
from os.path import exists
from time import time
from typing import (
    IO,
    Any,
    Callable,
    Generator,
    Literal,
    Optional,
    ParamSpec,
    Protocol,
    TypeVar,
    cast,
)

import pandas as pd

from meteostat.api.config import config
from meteostat.core.logger import logger


P = ParamSpec("P")
CacheableData = pd.DataFrame | dict | list | None
T = TypeVar("T", bound=CacheableData)


@contextmanager
def atomic_write(path: str, mode: str = "wb") -> Generator[IO[Any], None, None]:
    """
    Write a file atomically

    Data is written to a temporary file in the target directory, which then
    replaces the target. Concurrent readers see either the previous or the
    complete new file, never a partially written one.
    """
    fd, tmp_path = tempfile.mkstemp(dir=os.path.dirname(path) or ".", prefix=".tmp-")
    try:
        encoding = None if "b" in mode else "utf-8"
        with os.fdopen(fd, mode, encoding=encoding) as file:
            yield file
        os.replace(tmp_path, path)
    except BaseException:
        with suppress(FileNotFoundError):
            os.remove(tmp_path)
        raise


# Column of the pickle file that marks a cached None (see ``cache_none``).
# Plain empty files (written for None by earlier versions, also after
# transient errors) are still cache misses.
_NONE_MARKER = "__meteostat_cached_none__"

# Returned by ``_read_cached()`` for a cached None
_CACHED_NONE = object()


class _CachedFunc(Protocol[P, T]):
    """
    A cached function, preserving the `__wrapped__` attribute added by `functools.wraps`
    """

    __wrapped__: Callable[P, T]

    def __call__(self, *args: P.args, **kwargs: P.kwargs) -> T: ...


class CacheService:
    """
    Cache Service
    """

    _purged = False  # Flag to indicate if cache has been purged automatically

    @staticmethod
    def _write_pickle(path: str, df: Optional[pd.DataFrame]) -> None:
        """
        Persist a DataFrame in Pickle format
        """
        with atomic_write(path, "wb") as file:
            (pd.DataFrame() if df is None else df).to_pickle(file)

    @staticmethod
    def _read_pickle(path: str) -> Optional[pd.DataFrame]:
        """
        Read a pickle file into a DataFrame
        """
        df: pd.DataFrame = pd.read_pickle(path)
        return None if df.empty else df

    @staticmethod
    def _write_none(path: str) -> None:
        """
        Persist a cached None (pickle format only)
        """
        with atomic_write(path, "wb") as file:
            pd.DataFrame(columns=pd.Index([_NONE_MARKER])).to_pickle(file)

    @staticmethod
    def _write_json(path: str, data: dict | list) -> None:
        """
        Persist data in JSON format
        """
        with atomic_write(path, "w") as file:
            json.dump(data, file)

    @staticmethod
    def _read_json(path: str) -> dict | list:
        """
        Read JSON data into memory
        """
        with open(path, "r", encoding="utf-8") as file:
            raw = file.read()
        return json.loads(raw)

    @staticmethod
    def _func_to_uid(
        func: Callable[..., Any], args: tuple[Any, ...], kwargs: dict[str, Any]
    ) -> str:
        """
        Get a unique ID from a function call based on its module, name and arguments
        """
        return md5(
            ";".join(
                (
                    func.__module__,
                    getattr(func, "__name__", repr(func)),
                    *map(str, args),
                    *[f"{key}:{str(value)}" for key, value in kwargs.items()],
                )
            ).encode("utf-8")
        ).hexdigest()

    @staticmethod
    def create_cache_dir() -> None:
        """
        Create the cache directory if it doesn't exist
        """
        os.makedirs(config.cache_directory, exist_ok=True)

    @staticmethod
    def get_cache_path(uid: str, filetype: str) -> str:
        """
        Get path of a cached file based on its uid and file type
        """
        return config.cache_directory + os.sep + f"{uid}.{filetype}"

    @staticmethod
    def is_stale(path: str, ttl: int) -> bool:
        """
        Check if a cached file is stale based on its age and TTL

        ``config.cache_ttl`` is the maximum TTL of all cached data.
        """
        return time() - os.path.getmtime(path) > min(ttl, config.cache_ttl)

    @staticmethod
    def purge(ttl: Optional[int] = None) -> None:
        """
        Remove stale files from disk cache
        """
        if ttl is None:
            ttl = config.cache_ttl

        logger.debug("Removing cached files older than %s seconds", ttl)

        cache_dir = config.cache_directory

        if os.path.exists(cache_dir):
            # Get current time
            now = time()
            # Go through all files
            for file in os.listdir(cache_dir):
                # Get full path
                path = os.path.join(cache_dir, file)
                # Delete file if older than TTL. Another thread or process
                # may have replaced or removed it in the meantime.
                with suppress(FileNotFoundError):
                    if now - os.path.getmtime(path) > ttl and os.path.isfile(path):
                        os.remove(path)

    def persist(self, path: str, data: CacheableData, data_type: str) -> None:
        """
        Persist any given data under a specific path
        """
        try:
            # Create cache directory if it doesn't exist
            self.create_cache_dir()
            # Save data locally
            if data_type == "json" and isinstance(data, (dict, list)):
                self._write_json(path, data)
            elif data_type == "pickle" and (
                isinstance(data, pd.DataFrame) or data is None
            ):
                self._write_pickle(path, data)
        except OSError:
            # E.g. disk full, or the file is locked by a reader on Windows.
            # Not caching is better than failing the call.
            logger.warning("Could not write cache file %s", path, exc_info=True)

    def fetch(self, path: str, data_type: str) -> CacheableData:
        """
        Fetch data from a given path
        """
        if data_type == "json":
            return self._read_json(path)
        return self._read_pickle(path)

    def _read_cached(
        self, path: str, ttl: int, data_format: str
    ) -> CacheableData | Literal[False]:
        """
        Read a cached file if it exists and isn't stale (False otherwise)

        A missing or unreadable file (e.g. removed by a concurrent purge or left
        incomplete by a crashed process) is treated as a cache miss.
        """
        if ttl <= 0:
            return False
        try:
            if exists(path) and not self.is_stale(path, ttl):
                if data_format == "pickle":
                    df: pd.DataFrame = pd.read_pickle(path)
                    if df.empty and list(df.columns) == [_NONE_MARKER]:
                        return _CACHED_NONE  # type: ignore[return-value]
                    return None if df.empty else df
                return self.fetch(path, data_format)
        except Exception:  # pylint: disable=broad-exception-caught
            logger.debug("Could not read cache file %s", path, exc_info=True)
        return False

    def from_func(
        self,
        func: Callable[..., T],
        args: tuple[Any, ...],
        kwargs: dict[str, Any],
        ttl: int,
        data_format: str,
        cache_none: bool = False,
    ) -> T:
        """
        Cache a function's return value

        With ``cache_none``, a None return value is cached too (pickle format
        only), e.g. for data files which don't exist. Only use it for
        functions which return None for permanent conditions, not after
        transient errors.
        """
        uid = self._func_to_uid(func, args, kwargs)  # Get UID for function call
        path = self.get_cache_path(uid, data_format)  # Get the local cache path
        result = self._read_cached(path, ttl, data_format)

        cache_status = "is" if isinstance(result, pd.DataFrame) or result else "is not"
        logger.debug(
            "%s from module %s with args=%s and kwargs=%s returns %s and %s served from cache",
            getattr(func, "__name__", repr(func)),
            func.__module__,
            args,
            kwargs,
            data_format,
            cache_status,
        )

        if result is _CACHED_NONE:
            return cast(T, None)
        if isinstance(result, pd.DataFrame) or result:
            return cast(T, result)

        result = func(*args, **kwargs)
        if ttl > 0:
            if result is None and cache_none and data_format == "pickle":
                try:
                    self.create_cache_dir()
                    self._write_none(path)
                except OSError:
                    logger.warning("Could not write cache file %s", path, exc_info=True)
            else:
                self.persist(path, result, data_format)

        return result

    def cache(
        self,
        ttl: int | Callable[..., int] = 60 * 60 * 24,
        data_format: str = "json",
        cache_none: bool = False,
    ) -> Callable[[Callable[P, T]], _CachedFunc[P, T]]:
        """
        A simple decorator which caches a function's return value
        based on its payload.

        All data is persisted in either JSON or Pickle format. With
        ``cache_none``, a None return value is cached too (pickle format
        only, see ``from_func()``).
        """

        def decorator(func: Callable[P, T]) -> _CachedFunc[P, T]:
            @wraps(func)
            def wrapper(*args: P.args, **kwargs: P.kwargs) -> T:
                if not config.cache_enable:
                    logger.debug(
                        "Omitting cache for %s from module %s with args=%s and kwargs=%s",
                        getattr(func, "__name__", repr(func)),
                        func.__module__,
                        args,
                        kwargs,
                    )
                    return func(*args, **kwargs)
                if config.cache_autoclean and not self._purged:
                    self.purge()
                    self._purged = True
                return self.from_func(
                    func,
                    args,
                    kwargs,
                    ttl if isinstance(ttl, int) else ttl(*args, **kwargs),
                    data_format,
                    cache_none,
                )

            return wrapper

        return decorator


cache_service = CacheService()
purge = cache_service.purge
