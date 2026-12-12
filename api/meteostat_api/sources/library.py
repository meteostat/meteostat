"""
Meteostat Python library integration
"""

import os

import meteostat as ms


def configure_user_agent(version: str) -> None:
    """
    Identify the Meteostat API in the library's requests

    Sets ``ms.config.user_agent`` to ``meteostat-api/<version>``, unless
    ``MS_USER_AGENT`` is set.
    """
    if os.environ.get("MS_USER_AGENT"):
        return
    ms.config.user_agent = f"meteostat-api/{version}"
