"""
Provider test for Meteostat's real-time observations file
"""

from datetime import datetime, timedelta, timezone

import meteostat as ms
from meteostat.providers.meteostat.observations import fetch
from meteostat.typing import ObservationsRequest


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_observations():
    """
    The observations file covers many stations and the last few days
    """
    df = fetch(ObservationsRequest())

    assert df is not None and not df.empty, "No observations returned"
    assert list(df.index.names) == ["station", "time", "source"]
    for column in ("temp", "rhum", "prcp", "wspd", "pres"):
        assert column in df.columns, f"Column '{column}' is missing"

    assert df.index.get_level_values("station").nunique() > 1000
    assert "metar" in df.index.get_level_values("source")

    # The file is regenerated every few minutes
    latest = df.index.get_level_values("time").max()
    assert latest > _utcnow() - timedelta(hours=6), f"Latest observation: {latest}"


def test_latest_observations():
    """
    The latest weather at Frankfurt Airport is at most a few hours old
    """
    obs = ms.observations("10637")
    df = obs.fetch(latest=True)

    assert df is not None, "No observations for 10637"
    assert "temp" in df.columns, "Temperature is missing"
    temp = df["temp"].dropna()
    assert len(temp) == 1
    time, source = temp.index[0]
    assert time > _utcnow() - timedelta(hours=6)
    assert isinstance(source, str)
    assert obs.attribution.startswith("Meteostat")


def test_observations_parameters():
    """
    Only the requested parameters are returned
    """
    obs = ms.observations("10637", parameters=[ms.Parameter.TEMP, ms.Parameter.PRES])
    df = obs.fetch()

    assert df is not None, "No observations for 10637"
    assert list(df.columns) == ["temp", "pres"]
    assert df[["temp", "pres"]].notna().any(axis=1).all()
