"""
Unit tests for the cache time of monthly data
"""

from datetime import datetime

import pytest

from meteostat.enumerations import TTL
from meteostat.providers.meteostat import monthly


@pytest.mark.parametrize(
    "now, expected",
    [
        # December may still change
        (datetime(2027, 1, 3, 12), TTL.DAY),
        # Files from before January 8 are not used anymore
        (datetime(2027, 1, 10), 2 * TTL.DAY),
        (datetime(2027, 1, 31), 23 * TTL.DAY),
    ],
)
def test_cache_ttl(mocker, now, expected):
    """
    Files with a month in progress are not kept once the month is complete
    """
    mocker.patch.object(monthly, "datetime", wraps=datetime).now.return_value = now

    assert monthly.cache_ttl("10637") == expected
