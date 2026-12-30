"""
Test which parameters interpolate() interpolates conditionally

The code is licensed under the MIT license.
"""

from datetime import datetime
from unittest.mock import MagicMock

import pandas as pd
import pytest

from meteostat.api.interpolate import CONDITIONAL_PARAMETERS
from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Parameter
from meteostat.interpolation.adw import angular_distance_weighting


def _df(distances, **columns):
    time = datetime(2024, 1, 1)
    index = pd.MultiIndex.from_tuples(
        [(time, s) for s in "ABCD"[: len(distances)]],
        names=["time", "station"],
    )
    return pd.DataFrame(
        {"effective_distance": distances, "distance": distances, **columns},
        index=index,
    )


def _interpolate(df):
    ts = MagicMock(spec=TimeSeries)
    ts.freq = "1D"
    return angular_distance_weighting(power=2.0, conditional=CONDITIONAL_PARAMETERS)(
        df, ts, Point(50, 8, 100)
    )


@pytest.mark.parametrize("parameter", [Parameter.PRCP, Parameter.SNWD])
def test_conditional_parameters(parameter):
    assert parameter in CONDITIONAL_PARAMETERS


def test_no_snow_where_most_of_the_weight_has_none():
    # The snow-covered station has a weight of 1/4 of the bare one
    result = _interpolate(_df([1000.0, 2000.0], snwd=[0.0, 20.0]))
    assert result["snwd"].iloc[0] == 0.0


def test_snow_depth_of_the_snow_covered_stations():
    # Snow-covered stations: weights 1 and 1/4 (of 1 + 1/4 + 1/9)
    result = _interpolate(_df([1000.0, 2000.0, 3000.0], snwd=[10.0, 30.0, 0.0]))
    assert result["snwd"].iloc[0] == pytest.approx((10.0 + 30.0 * 0.25) / 1.25)
