"""
Network Service

The Network Service provides methods to send HTTP requests
considering the Meteostat configuration.
"""

import os
import threading
import time
from http.cookiejar import DefaultCookiePolicy
from io import BytesIO
from typing import Any, Optional

import pandas as pd
import requests

from meteostat import __version__
from meteostat.core.logger import logger
from meteostat.api.config import config


def get_user_agent(default: Optional[str] = None) -> Optional[str]:
    """
    Get the User-Agent to identify with

    Order: the given default (usually a provider's config setting),
    ``config.user_agent``. None if none is set.
    """
    return default or config.user_agent


# Servers and firewalls drop idle connections: don't reuse older ones (seconds)
MAX_SESSION_AGE = 10

_local = threading.local()


def get_session() -> requests.Session:
    """
    Get the session of the current thread

    It keeps connections open for a short time, so that several files of a host
    are downloaded without connecting again. Sessions are not shared between
    threads, nor with forked processes, and don't store cookies.
    """
    now = time.monotonic()
    if (
        getattr(_local, "pid", None) != os.getpid()
        or now - _local.created > MAX_SESSION_AGE
    ):
        _local.session = requests.Session()
        _local.session.cookies.set_policy(DefaultCookiePolicy(allowed_domains=[]))
        _local.pid = os.getpid()
        _local.created = now
    return _local.session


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
                response = get_session().get(
                    url,
                    params=params,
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
