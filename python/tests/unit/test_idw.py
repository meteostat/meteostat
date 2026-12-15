"""
Test IDW (Inverse Distance Weighting) interpolation

The code is licensed under the MIT license.
"""

from typing import Optional

import pytest

import numpy as np
import pandas as pd
from datetime import datetime
from unittest.mock import MagicMock

from meteostat.interpolation.idw import inverse_distance_weighting
from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries


class TestIDW:
    """Test IDW interpolation handles edge cases correctly"""

    def _create_mock_timeseries(self, freq: Optional[str] = "h") -> TimeSeries:
        """Create a mock TimeSeries object."""
        ts = MagicMock(spec=TimeSeries)
        ts.freq = freq
        return ts

    def test_zero_weight_sum_returns_nan_not_zero(self):
        """When all weights sum to zero, IDW should handle it gracefully"""
        time = datetime(2024, 1, 1, 12, 0)
        df = pd.DataFrame(
            {
                "effective_distance": [1e308, 1e308],
                "temp": [20.0, 25.0],
                "latitude": [50.0, 51.0],
                "longitude": [8.0, 9.0],
                "elevation": [100, 200],
                "distance": [1000, 2000],
            },
            index=pd.MultiIndex.from_tuples(
                [(time, "A"), (time, "B")], names=["time", "station"]
            ),
        )

        point = Point(50.5, 8.5, 150)
        ts = self._create_mock_timeseries()

        idw_func = inverse_distance_weighting(power=2.0)
        result = idw_func(df, ts, point)

        if result.empty:
            pass
        elif "temp" in result.columns:
            temp_val = result["temp"].iloc[0]
            assert np.isnan(temp_val) or (19 < temp_val < 26)

    def test_valid_weights_sum_zero_returns_nan_not_zero(self):
        """When valid weights for a column sum to zero, result should be NaN, not 0"""
        time = datetime(2024, 1, 1, 12, 0)

        df = pd.DataFrame(
            {
                "effective_distance": [0.001, 1e308],
                "temp": [np.nan, 25.0],
                "latitude": [50.0, 51.0],
                "longitude": [8.0, 9.0],
                "elevation": [100, 200],
                "distance": [1, 1000000],
            },
            index=pd.MultiIndex.from_tuples(
                [(time, "A"), (time, "B")], names=["time", "station"]
            ),
        )

        point = Point(50.0, 8.0, 100)
        ts = self._create_mock_timeseries()

        idw_func = inverse_distance_weighting(power=2.0)
        result = idw_func(df, ts, point)

        assert not result.empty and "temp" in result.columns

        temp_val = result["temp"].iloc[0]

        assert np.isnan(temp_val) or abs(temp_val - 25.0) < 1.0

    def test_underflow_weights_returns_nan_not_zero(self):
        """When weights underflow to zero, result should be NaN or skip, not 0"""
        time = datetime(2024, 1, 1, 12, 0)

        df = pd.DataFrame(
            {
                "effective_distance": [1e160, 1e160, 1e160],
                "temp": [20.0, 22.0, 24.0],
                "latitude": [50.0, 51.0, 52.0],
                "longitude": [8.0, 9.0, 10.0],
                "elevation": [100, 200, 300],
                "distance": [1e10, 1e10, 1e10],
            },
            index=pd.MultiIndex.from_tuples(
                [(time, "A"), (time, "B"), (time, "C")], names=["time", "station"]
            ),
        )

        point = Point(50.5, 8.5, 150)
        ts = self._create_mock_timeseries()

        idw_func = inverse_distance_weighting(power=2.0)
        result = idw_func(df, ts, point)

        if not result.empty and "temp" in result.columns:
            temp_val = result["temp"].iloc[0]

            assert np.isnan(temp_val) or (19 < temp_val < 25)

    def test_normal_case_still_works(self):
        """Normal distances should produce valid interpolation"""
        time = datetime(2024, 1, 1, 12, 0)

        df = pd.DataFrame(
            {
                "effective_distance": [10.0, 20.0, 30.0],
                "temp": [20.0, 22.0, 24.0],
                "latitude": [50.0, 50.1, 50.2],
                "longitude": [8.0, 8.1, 8.2],
                "elevation": [100, 110, 120],
                "distance": [10, 20, 30],
            },
            index=pd.MultiIndex.from_tuples(
                [(time, "A"), (time, "B"), (time, "C")], names=["time", "station"]
            ),
        )

        point = Point(50.05, 8.05, 105)
        ts = self._create_mock_timeseries()

        idw_func = inverse_distance_weighting(power=2.0)
        result = idw_func(df, ts, point)

        assert not result.empty
        assert "temp" in result.columns

        temp_val = result["temp"].iloc[0]
        assert np.isfinite(temp_val)
        assert 19 < temp_val < 25

    def test_non_datetime_time_index_is_preserved(self):
        """
        Granularities without a regular frequency (e.g. normals, grouped by
        calendar month) group by a plain int "time" level, not a real
        timestamp. The result index must preserve that int rather than
        being coerced into a DatetimeIndex, which silently reinterprets a
        small int as nanoseconds since the epoch (e.g. month `6` becomes
        1970-01-01T00:00:00.000000006) and later breaks source-priority
        lookups downstream in squash_df with a non-string index value.
        """
        month = 6

        df = pd.DataFrame(
            {
                "effective_distance": [10.0, 20.0],
                "temp": [20.0, 22.0],
                "latitude": [50.0, 51.0],
                "longitude": [8.0, 9.0],
                "elevation": [100, 200],
                "distance": [10, 20],
            },
            index=pd.MultiIndex.from_tuples(
                [(month, "A"), (month, "B")], names=["time", "station"]
            ),
        )

        point = Point(50.5, 8.5, 150)
        # Normals-like granularity: no regular frequency
        ts = self._create_mock_timeseries(freq=None)

        idw_func = inverse_distance_weighting(power=2.0)
        result = idw_func(df, ts, point)

        assert not result.empty
        assert not isinstance(result.index, pd.DatetimeIndex)
        assert result.index.tolist() == [month]

    def test_all_nan_column_returns_nan(self):
        """When all stations have NaN for a column, result should be NaN"""
        time = datetime(2024, 1, 1, 12, 0)

        df = pd.DataFrame(
            {
                "effective_distance": [10.0, 20.0],
                "temp": [np.nan, np.nan],
                "prcp": [5.0, 10.0],
                "latitude": [50.0, 51.0],
                "longitude": [8.0, 9.0],
                "elevation": [100, 200],
                "distance": [10, 20],
            },
            index=pd.MultiIndex.from_tuples(
                [(time, "A"), (time, "B")], names=["time", "station"]
            ),
        )

        point = Point(50.5, 8.5, 150)
        ts = self._create_mock_timeseries()

        idw_func = inverse_distance_weighting(power=2.0)
        result = idw_func(df, ts, point)

        assert not result.empty
        assert np.isnan(result["temp"].iloc[0])
        assert np.isfinite(result["prcp"].iloc[0])


def _reference_idw(df: pd.DataFrame, freq: Optional[str], power: float = 2.0):
    """
    Per-timestamp reference implementation (the previous loop) for the
    vectorized IDW
    """
    rows = []
    for time_idx, group in df.groupby(pd.Grouper(level="time", freq=freq)):
        if group.empty:
            continue
        distance = group["effective_distance"]
        if distance.min() == 0:
            weights = (distance == 0).astype(float)
        else:
            weights = 1.0 / (distance**power)
        if weights.sum() == 0 or np.isnan(weights.sum()):
            continue
        weights = weights / weights.sum()
        row = {}
        for col in ("temp", "prcp"):
            valid = group[col].notna()
            valid_weights = weights[valid]
            if not valid.any() or valid_weights.sum() == 0:
                row[col] = np.nan
            else:
                valid_weights = valid_weights / valid_weights.sum()
                row[col] = (group.loc[valid, col] * valid_weights).sum()
        rows.append((time_idx, row))
    return rows


class TestIDWVectorized:
    """The vectorized IDW gives the same result as a per-timestamp loop"""

    def _df(self, times, distances, temps, prcps):
        index = pd.MultiIndex.from_tuples(
            [(t, s) for t in times for s in ("A", "B", "C")],
            names=["time", "station"],
        )
        n = len(index)
        return pd.DataFrame(
            {
                "effective_distance": distances,
                "temp": temps,
                "prcp": prcps,
                "latitude": [50.0] * n,
                "longitude": [8.0] * n,
                "elevation": [100] * n,
                "distance": distances,
            },
            index=index,
        )

    def test_multiple_timestamps_match_reference(self):
        times = [datetime(2024, 1, 1, h) for h in (0, 1, 2, 5)]  # gap 3-4h
        distances = [
            *(10.0, 20.0, 30.0),
            *(0.0, 20.0, 30.0),  # station at the exact location
            *(10.0, np.nan, 30.0),  # missing distance
            *(1e308, 1e308, 1e308),  # weights sum to zero: skipped
        ]
        temps = [1.0, 2.0, 3.0, np.nan, 5.0, 6.0, 7.0, 8.0, np.nan, 1.0, 2.0, 3.0]
        prcps = [np.nan, np.nan, np.nan, 1.0, 2.0, 3.0, 0.0, 1.0, 2.0, 1.0, 1.0, 1.0]
        df = self._df(times, distances, temps, prcps)
        ts = MagicMock(spec=TimeSeries)
        ts.freq = "h"

        result = inverse_distance_weighting(power=2.0)(df, ts, Point(50, 8, 100))
        expected = _reference_idw(df, "h")

        assert result.index.tolist() == [time for time, _ in expected]
        for time, row in expected:
            for col, value in row.items():
                actual = result.loc[time, col]
                if np.isnan(value):
                    assert np.isnan(actual), (time, col)
                else:
                    assert actual == pytest.approx(value), (time, col)
        # The station at the exact location has no temp: NaN, not the others
        assert np.isnan(result.loc[times[1], "temp"])
        assert result.loc[times[1], "prcp"] == pytest.approx(1.0)
        assert result["distance"].eq(0).all()
        assert result["elevation"].eq(100).all()

    def test_int_time_index_is_int64(self):
        df = self._df(
            [1, 2],
            [10.0, 20.0, 30.0, 10.0, 20.0, 30.0],
            [1.0, 2.0, 3.0, 4.0, 5.0, 6.0],
            [0.0] * 6,
        )
        df.index = df.index.set_levels(df.index.levels[0].astype("int32"), level="time")
        ts = MagicMock(spec=TimeSeries)
        ts.freq = None

        result = inverse_distance_weighting(power=2.0)(df, ts, Point(50, 8, 100))

        assert result.index.dtype == "int64"
        assert result.index.tolist() == [1, 2]

    @pytest.mark.parametrize("power", [2.0, 0])
    def test_station_ordered_rows_with_gaps_match_reference(self, power):
        """Rows ordered by station (as ts.fetch() returns them), with gaps"""
        times = [datetime(2024, 1, 1, h) for h in range(5)]
        rows = [
            (time, station)
            for station in ("A", "B", "C")
            for time in times
            if station != "A" or time.hour not in (1, 3)
        ]
        distances = {"A": 0.0, "B": 10.0, "C": 20.0}
        n = len(rows)
        df = pd.DataFrame(
            {
                "effective_distance": [distances[station] for _, station in rows],
                "temp": np.arange(n, dtype=float),
                "prcp": np.arange(n, dtype=float)[::-1],
                "latitude": [50.0] * n,
                "longitude": [8.0] * n,
                "elevation": [100] * n,
                "distance": [distances[station] for _, station in rows],
            },
            index=pd.MultiIndex.from_tuples(rows, names=["time", "station"]),
        )
        ts = MagicMock(spec=TimeSeries)
        ts.freq = "h"

        result = inverse_distance_weighting(power=power)(df, ts, Point(50, 8, 100))
        expected = _reference_idw(df, "h", power)

        assert result.index.tolist() == times
        assert [time for time, _ in expected] == times
        for time, row in expected:
            for col, value in row.items():
                assert result.loc[time, col] == pytest.approx(value), (time, col)

    def test_power_zero_includes_stations_without_distance(self):
        """With equal weights, an unknown effective distance doesn't matter"""
        times = [datetime(2024, 1, 1, h) for h in range(3)]
        distances = [
            *(10.0, 20.0, np.nan),
            *(np.nan, np.nan, np.nan),  # only stations without a distance
            *(0.0, 20.0, np.nan),  # station at the exact location
        ]
        temps = [1.0, 2.0, 6.0, 4.0, 5.0, 9.0, 7.0, 8.0, 9.0]
        df = self._df(times, distances, temps, [0.0] * 9)
        ts = MagicMock(spec=TimeSeries)
        ts.freq = "h"

        result = inverse_distance_weighting(power=0)(df, ts, Point(50, 8, 100))

        assert result.index.tolist() == times
        assert result["temp"].tolist() == pytest.approx([3.0, 6.0, 7.0])
