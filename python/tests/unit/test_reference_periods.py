"""
Tests for the choice of the reference period of climate normals
"""

import pandas as pd

import meteostat as ms
from meteostat.api.timeseries import TimeSeries
from meteostat.core.normals import MAIN_PARAMETERS, _complete


def _normals(values: dict[str, dict[str, float | None]]) -> TimeSeries:
    """Climate normals of several stations, the same for all months"""
    df = pd.concat(
        {
            station: pd.DataFrame(row, index=range(1, 13), dtype=float)
            for station, row in values.items()
        },
        names=["station", "time"],
    )

    class Stub:
        def fetch(self):
            return df

    return Stub()  # type: ignore[return-value]


def test_one_station_has_both():
    both = {"temp": 10.0, "prcp": 50.0}
    only_temp, only_prcp = {**both, "prcp": None}, {**both, "temp": None}
    assert _complete(_normals({"A": both, "B": only_temp}), MAIN_PARAMETERS)
    assert not _complete(_normals({"A": only_temp, "B": only_prcp}), MAIN_PARAMETERS)
    assert _complete(_normals({"A": only_temp, "B": only_prcp}), [ms.Parameter.TEMP])
    assert not _complete(None, MAIN_PARAMETERS)
