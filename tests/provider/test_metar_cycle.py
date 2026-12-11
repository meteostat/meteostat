"""
Provider test for NOAA's METAR cycle files
"""

from datetime import datetime, timedelta, timezone

from meteostat.enumerations import Parameter
from meteostat.providers.noaa import metar_cycle
from meteostat.typing import ProviderRequest, Station


def _utcnow() -> datetime:
    return datetime.now(timezone.utc).replace(tzinfo=None)


def test_metar_cycle():
    """
    The latest METAR cycles cover many stations worldwide
    """
    df = metar_cycle.get_df(_utcnow())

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
    now = _utcnow()
    df = metar_cycle.fetch(
        ProviderRequest(
            station=Station(id="10637"),
            parameters=[Parameter.TEMP],
            start=now - timedelta(hours=3),
            end=now,
        )
    )

    assert df is not None and not df.empty, "No METAR reports for 10637"
    assert df["temp"].notna().all()
