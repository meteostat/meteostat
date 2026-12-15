import functools
from io import BytesIO
from typing import Any, Callable, Optional, ParamSpec, TypeVar, cast

import pandas as pd
from requests import HTTPError

from meteostat.core.logger import logger
from meteostat.core.network import network_service

T = TypeVar("T")
P = ParamSpec("P")
F = TypeVar("F", bound=Callable[..., Any])


def _get_station_year_info(args: tuple) -> str:
    """
    Get station and year info
    """
    station = args[0] if len(args) > 0 else None
    year = args[1] if len(args) > 1 else None

    info = "no station or year info"

    if station is not None:
        info = f'station "{station}"'
    if year is not None:
        info += f' and year "{year}"'

    return info


def not_found_as_none(func: Callable[P, Optional[T]]) -> Callable[P, Optional[T]]:
    """
    Decorator which returns None if the data file doesn't exist (404)

    Other errors are raised. Put it below ``cache_service.cache(...,
    cache_none=True)`` and ``handle_exceptions`` above the cache: a missing
    file is then cached, transient errors (timeouts, 5xx) aren't.
    """

    @functools.wraps(func)
    def wrapper(*args: P.args, **kwargs: P.kwargs) -> Optional[T]:
        try:
            return func(*args, **kwargs)
        except HTTPError as error:
            if error.response is not None and error.response.status_code == 404:
                logger.info(
                    f"Data file for {_get_station_year_info(args)} was not found"
                )
                return None
            raise

    return wrapper


def handle_exceptions(func: F) -> F:
    """
    Decorator to handle exceptions during data fetching

    Returns None instead of raising. It keeps the type of the decorated
    function (e.g. a cached function).
    """

    @functools.wraps(func)
    def wrapper(*args: Any, **kwargs: Any) -> Any:
        try:
            return func(*args, **kwargs)
        except HTTPError as error:
            status_code = (
                error.response.status_code if error.response is not None else None
            )
            if status_code == 404:
                logger.info(
                    f"Data file for {_get_station_year_info(args)} was not found"
                )
            else:
                logger.warning(
                    f"HTTP error while loading data file for {_get_station_year_info(args)} (status: {status_code})",
                    exc_info=True,
                )
        except Exception:
            logger.warning(
                f"Could not load data file for {_get_station_year_info(args)}",
                exc_info=True,
            )
        return None

    return cast(F, wrapper)


def read_csv_gz(url: str) -> pd.DataFrame:
    """
    Download a gzipped CSV file through the network service and parse it

    Unlike ``pd.read_csv(url)``, the request uses the Meteostat
    configuration (User-Agent, proxies, timeout and retries).
    Raises ``requests.HTTPError`` on HTTP errors.
    """
    response = network_service.get(url)
    response.raise_for_status()

    return pd.read_csv(BytesIO(response.content), sep=",", compression="gzip")
