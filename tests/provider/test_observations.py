"""
Provider test for Meteostat's real-time observations file
"""

from datetime import datetime, timedelta, timezone

import pandas as pd

import meteostat as ms
from meteostat.providers.meteostat.observations import fetch
from meteostat.typing import ProviderRequest, Station


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_observations():
    """
    The observations of Frankfurt Airport are at most a few hours old
    """
    now = _utcnow()
    df = fetch(
        ProviderRequest(
            station=Station(id="10637"),
            parameters=[ms.Parameter.TEMP],
            start=now - timedelta(days=1),
            end=now,
        )
    )

    assert df is not None and not df.empty, "No observations for 10637"
    assert list(df.index.names) == ["time", "source"]
    for column in ("temp", "rhum", "wspd", "pres"):
        assert column in df.columns, f"Column '{column}' is missing"

    assert "metar" in df.index.get_level_values("source")

    # The file is regenerated every few minutes
    latest = df.index.get_level_values("time").max()
    assert latest > now - timedelta(hours=6), f"Latest observation: {latest}"


def test_subhourly():
    """
    ms.subhourly() returns the observations with their original times
    """
    now = _utcnow()
    ts = ms.subhourly("10637", now - timedelta(days=1), now)
    df = ts.fetch()

    assert df is not None, "No observations for 10637"
    minutes = pd.Series(df.index).dt.minute
    assert (minutes != 0).any(), "Only full hours returned"
    assert ts.attribution.startswith("Meteostat")
