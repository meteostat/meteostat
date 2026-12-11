"""
Provider test for NOAA's METAR cycle files
"""

from datetime import datetime, timedelta, timezone

from meteostat.providers.noaa.metar_cycle import fetch
from meteostat.typing import ObservationsRequest


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_metar_cycle():
    """
    The latest METAR cycles cover many stations worldwide
    """
    df = fetch(ObservationsRequest())

    assert df is not None and not df.empty, "No METAR reports returned"
    assert list(df.index.names) == ["station", "time", "source"]
    assert df.index.get_level_values("station").nunique() > 1000
    assert set(df.index.get_level_values("source")) == {"metar"}

    for column in ("temp", "rhum", "wspd", "pres"):
        assert df[column].notna().mean() > 0.8, f"Too many missing {column} values"

    # Reports of the latest cycles only
    times = df.index.get_level_values("time")
    assert times.max() > _utcnow() - timedelta(hours=2), f"Latest: {times.max()}"
    assert times.min() > _utcnow() - timedelta(hours=6), f"Earliest: {times.min()}"


def test_metar_cycle_station():
    """
    Frankfurt Airport reports every 30 minutes
    """
    df = fetch(ObservationsRequest(station=["10637"]))

    assert df is not None and not df.empty, "No METAR reports for 10637"
    assert df["temp"].notna().all()
