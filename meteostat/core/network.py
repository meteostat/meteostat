"""
Network Service

The Network Service provides methods to send HTTP requests
considering the Meteostat configuration.
"""

import time
from contextlib import contextmanager
from contextvars import ContextVar
from io import BytesIO
from typing import Any, Generator, Optional

import pandas as pd
import requests

from meteostat import __version__
from meteostat.core.logger import logger
from meteostat.api.config import config


# Per-call User-Agent (e.g. ms.hourly(..., user_agent="...")). A context
# variable keeps it local to the current thread or asyncio task.
_user_agent: ContextVar[Optional[str]] = ContextVar(
    "meteostat_user_agent", default=None
)


@contextmanager
def use_user_agent(user_agent: Optional[str]) -> Generator[None, None, None]:
    """
    Set a User-Agent for all calls inside the context.

    Providers which require a User-Agent use it instead of their configured
    one. If None, the outer or configured User-Agent is used.
    """
    token = _user_agent.set(user_agent or _user_agent.get())
    try:
        yield
    finally:
        _user_agent.reset(token)


def get_user_agent(default: Optional[str] = None) -> Optional[str]:
    """
    Get the User-Agent to identify with

    Order: the current call's User-Agent, the given default (usually a
    provider's config setting), ``config.user_agent``. None if none is set.
    """
    return _user_agent.get() or default or config.user_agent


class NetworkService:
    """
    Network Service
    """

    @staticmethod
    def _process_headers(headers: dict[str, str]) -> dict[str, str]:
        """
        Process headers
        """

        headers.setdefault("User-Agent", get_user_agent() or f"meteostat/{__version__}")
        headers["X-Meteostat-Version"] = __version__

        return headers

    def get(
        self,
        url: str,
        params: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
        stream: Optional[bool] = None,
    ) -> requests.Response:
        """
        Send a GET request using the Meteostat configuration, with retry on failure.

        4xx client error responses are returned directly without retrying.
        5xx server errors and connection errors trigger retries with exponential backoff.
        """
        if headers is None:
            headers = {}

        headers = self._process_headers(headers)

        max_retries = max(0, config.network_max_retries)

        for attempt in range(max_retries + 1):
            try:
                response = requests.get(
                    url,
                    params,
                    headers=headers,
                    stream=stream,
                    proxies=config.network_proxies,
                    timeout=config.network_timeout,
                )
                # Return immediately for non-server-error responses (including 4xx)
                if response.status_code < 500:
                    return response
                logger.warning(
                    "Request to '%s' returned status %s (attempt %s/%s)",
                    url,
                    response.status_code,
                    attempt + 1,
                    max_retries + 1,
                )
                # For 5xx responses, retry with backoff; on final attempt, return the response
                if attempt == max_retries:
                    return response
                # Release connection before sleeping to avoid leaking file descriptors
                response.close()
            except requests.RequestException as exc:
                logger.warning(
                    "Request to '%s' failed (attempt %s/%s): %s",
                    url,
                    attempt + 1,
                    max_retries + 1,
                    exc,
                )
                if attempt == max_retries:
                    raise

            time.sleep(2**attempt)

        # Unreachable: the loop always returns or raises on the final attempt
        raise RuntimeError(
            "NetworkService.get() failed without raising an exception"
        )  # pragma: no cover

    def get_from_mirrors(
        self,
        mirrors: list[str],
        params: Optional[dict[str, Any]] = None,
        headers: Optional[dict[str, str]] = None,
        stream: Optional[bool] = None,
    ) -> Optional[requests.Response]:
        """
        Send a GET request to multiple mirrors using the Meteostat configuration
        """
        for mirror in mirrors:
            try:
                response = self.get(
                    mirror,
                    params=params,
                    headers=headers,
                    stream=stream,
                )
                if response.status_code == 200:
                    return response
            except requests.RequestException:
                logger.warning("Could not fetch data from '%s'", mirror)
                continue
        return None

    def get_parquet(self, url: str) -> pd.DataFrame:
        """
        Download a Parquet file and read it into a DataFrame

        Raises on HTTP errors.
        """
        logger.info("Downloading Parquet file from '%s'", url)

        response = self.get(url)
        response.raise_for_status()

        return pd.read_parquet(BytesIO(response.content), engine="pyarrow")


network_service = NetworkService()
