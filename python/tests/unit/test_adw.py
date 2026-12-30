"""
Test ADW (Angular Distance Weighting) interpolation

The code is licensed under the MIT license.
"""

from typing import Optional

import pytest

import numpy as np
import pandas as pd
from datetime import datetime
from unittest.mock import MagicMock

from meteostat.interpolation.adw import angular_distance_weighting
from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries


class TestADW:
    """Test ADW interpolation handles edge cases correctly"""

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

        idw_func = angular_distance_weighting(power=2.0)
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

        idw_func = angular_distance_weighting(power=2.0)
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

        idw_func = angular_distance_weighting(power=2.0)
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

        idw_func = angular_distance_weighting(power=2.0)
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

        idw_func = angular_distance_weighting(power=2.0)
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

        idw_func = angular_distance_weighting(power=2.0)
        result = idw_func(df, ts, point)

        assert not result.empty
        assert np.isnan(result["temp"].iloc[0])
        assert np.isfinite(result["prcp"].iloc[0])


def _reference_idw(df: pd.DataFrame, freq: Optional[str], power: float = 2.0):
    """
    Per-timestamp reference implementation for the vectorized ADW: a station
    at the point (horizontal distance zero) is used alone where it has data
    """
    rows = []
    for time_idx, group in df.groupby(pd.Grouper(level="time", freq=freq)):
        if group.empty:
            continue
        distance = group["effective_distance"]
        at_point = group["distance"] == 0
        with np.errstate(divide="ignore", over="ignore"):
            idw = 1.0 / (distance**power)
        if not np.nansum(np.where(at_point, 1.0, idw)) > 0:
            continue
        weights = idw.where(~at_point, 0.0)
        row = {}
        for col in ("temp", "prcp"):
            valid = group[col].notna() & distance.notna()
            if (valid & at_point).any():
                valid = valid & at_point
                valid_weights = at_point.astype(float)[valid]
            else:
                valid_weights = _angular(group[valid], weights[valid])
            if not valid.any() or valid_weights.sum() == 0:
                row[col] = np.nan
            else:
                valid_weights = valid_weights / valid_weights.sum()
                row[col] = (group.loc[valid, col] * valid_weights).sum()
        rows.append((time_idx, row))
    return rows


def _angular(group: pd.DataFrame, weights: pd.Series) -> pd.Series:
    """
    Shepard's angular factor, station by station (point at 50, 8)
    """
    x = (group["longitude"] - 8) * 111.32 * np.cos(np.radians(50))
    y = (group["latitude"] - 50) * 110.57
    angle = np.arctan2(y, x).to_numpy()
    w = weights.to_numpy()
    factor = np.ones(len(w))
    for i in range(len(w)):
        j = np.arange(len(w)) != i
        if w[j].sum() > 0:
            factor[i] += np.sum(w[j] * (1 - np.cos(angle[i] - angle[j]))) / np.sum(w[j])
    return weights * factor


class TestADWVectorized:
    """The vectorized ADW gives the same result as a per-timestamp loop"""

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
                "latitude": [50.0, 50.1, 49.95] * (n // 3),
                "longitude": [8.1, 8.0, 7.9] * (n // 3),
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

        result = angular_distance_weighting(power=2.0)(df, ts, Point(50, 8, 100))
        expected = _reference_idw(df, "h")

        assert result.index.tolist() == [time for time, _ in expected]
        for time, row in expected:
            for col, value in row.items():
                actual = result.loc[time, col]
                if np.isnan(value):
                    assert np.isnan(actual), (time, col)
                else:
                    assert actual == pytest.approx(value), (time, col)
        # The station at the exact location has no temp: the others fill in
        assert result.loc[times[1], "temp"] == pytest.approx(
            (5 / 400 + 6 / 900) / (1 / 400 + 1 / 900)
        )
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

        result = angular_distance_weighting(power=2.0)(df, ts, Point(50, 8, 100))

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

        result = angular_distance_weighting(power=power)(df, ts, Point(50, 8, 100))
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
        # All stations in the same direction: no angular effect
        df["latitude"], df["longitude"] = 50.0, 8.1
        ts = MagicMock(spec=TimeSeries)
        ts.freq = "h"

        result = angular_distance_weighting(power=0)(df, ts, Point(50, 8, 100))

        assert result.index.tolist() == times
        assert result["temp"].tolist() == pytest.approx([3.0, 6.0, 7.0])


class TestADWCircularAndConditional:
    """Vector-averaged directions and conditional amounts"""

    def _df(self, distances, **columns):
        time = datetime(2024, 1, 1)
        index = pd.MultiIndex.from_tuples(
            [(time, s) for s in "ABCD"[: len(distances)]],
            names=["time", "station"],
        )
        return pd.DataFrame(
            {"effective_distance": distances, "distance": distances, **columns},
            index=index,
        )

    def _ts(self):
        ts = MagicMock(spec=TimeSeries)
        ts.freq = "h"
        return ts

    def test_directions_are_averaged_as_vectors(self):
        df = self._df([1000.0, 1000.0], wdir=[350.0, 10.0])
        result = angular_distance_weighting(power=2.0, circular=["wdir"])(
            df, self._ts(), Point(50, 8, 100)
        )
        direction = result["wdir"].iloc[0]
        assert min(direction, 360 - direction) == pytest.approx(0.0, abs=1e-9)

    def test_weighted_direction(self):
        # Weights 1 and 1/4: closer to 90° than to 180°
        df = self._df([1000.0, 2000.0], wdir=[90.0, 180.0])
        result = angular_distance_weighting(power=2.0, circular=["wdir"])(
            df, self._ts(), Point(50, 8, 100)
        )
        # sin: 1 * 1 + 0.25 * 0, cos: 1 * 0 + 0.25 * -1
        expected = np.degrees(np.arctan2(1.0, -0.25))
        assert result["wdir"].iloc[0] == pytest.approx(expected)

    def test_directions_which_cancel_out_are_nan(self):
        df = self._df([1000.0, 1000.0], wdir=[0.0, 180.0])
        result = angular_distance_weighting(power=2.0, circular=["wdir"])(
            df, self._ts(), Point(50, 8, 100)
        )
        assert np.isnan(result["wdir"].iloc[0])

    def test_directions_are_weighted_by_vector_lengths(self):
        df = self._df([1000.0, 1000.0], wdir=[90.0, 0.0], wspd=[10.0, 0.0])
        result = angular_distance_weighting(
            power=2.0, circular=["wdir"], vector_lengths={"wdir": "wspd"}
        )(df, self._ts(), Point(50, 8, 100))
        # Calm (reported as 0°) doesn't pull the direction to north
        assert result["wdir"].iloc[0] == pytest.approx(90.0)
        # Without lengths, calm counts as a north vector
        unit = angular_distance_weighting(power=2.0, circular=["wdir"])(
            df, self._ts(), Point(50, 8, 100)
        )
        assert unit["wdir"].iloc[0] == pytest.approx(45.0)

    def test_stronger_winds_weigh_more(self):
        df = self._df([1000.0, 1000.0], wdir=[90.0, 180.0], wspd=[30.0, 10.0])
        result = angular_distance_weighting(
            power=2.0, circular=["wdir"], vector_lengths={"wdir": "wspd"}
        )(df, self._ts(), Point(50, 8, 100))
        expected = np.degrees(np.arctan2(30.0, -10.0))
        assert result["wdir"].iloc[0] == pytest.approx(expected)

    def test_calm_everywhere_has_no_direction(self):
        df = self._df([1000.0, 2000.0], wdir=[0.0, 0.0], wspd=[0.0, 0.0])
        result = angular_distance_weighting(
            power=2.0, circular=["wdir"], vector_lengths={"wdir": "wspd"}
        )(df, self._ts(), Point(50, 8, 100))
        assert np.isnan(result["wdir"].iloc[0])

    def test_directions_without_length_are_left_out(self):
        df = self._df([1000.0, 1000.0], wdir=[90.0, 0.0], wspd=[10.0, np.nan])
        result = angular_distance_weighting(
            power=2.0, circular=["wdir"], vector_lengths={"wdir": "wspd"}
        )(df, self._ts(), Point(50, 8, 100))
        assert result["wdir"].iloc[0] == pytest.approx(90.0)

    def test_directions_without_circular_are_plain_averages(self):
        df = self._df([1000.0, 1000.0], wdir=[350.0, 10.0])
        result = angular_distance_weighting(power=2.0)(
            df, self._ts(), Point(50, 8, 100)
        )
        assert result["wdir"].iloc[0] == pytest.approx(180.0)

    def test_conditional_dry_when_wet_stations_have_less_weight(self):
        # Wet station has a weight of 1/4 of the dry one: dry
        df = self._df([1000.0, 2000.0], prcp=[0.0, 4.0])
        result = angular_distance_weighting(power=2.0, conditional=["prcp"])(
            df, self._ts(), Point(50, 8, 100)
        )
        assert result["prcp"].iloc[0] == 0.0

    def test_conditional_wet_averages_wet_stations_only(self):
        # Wet stations: weights 1 and 1/4 (of 1 + 1/4 + 1/9): wet
        df = self._df([1000.0, 2000.0, 3000.0], prcp=[2.0, 7.0, 0.0])
        result = angular_distance_weighting(power=2.0, conditional=["prcp"])(
            df, self._ts(), Point(50, 8, 100)
        )
        expected = (2.0 * 1 + 7.0 * 0.25) / 1.25
        assert result["prcp"].iloc[0] == pytest.approx(expected)

    def test_conditional_ignores_missing_values(self):
        df = self._df([1000.0, 2000.0], prcp=[np.nan, 3.0])
        result = angular_distance_weighting(power=2.0, conditional=["prcp"])(
            df, self._ts(), Point(50, 8, 100)
        )
        assert result["prcp"].iloc[0] == pytest.approx(3.0)

    def test_conditional_all_missing_is_nan(self):
        df = self._df([1000.0, 2000.0], prcp=[np.nan, np.nan], temp=[1.0, 2.0])
        result = angular_distance_weighting(power=2.0, conditional=["prcp"])(
            df, self._ts(), Point(50, 8, 100)
        )
        assert np.isnan(result["prcp"].iloc[0])
        assert np.isfinite(result["temp"].iloc[0])


class TestADWDirections:
    """Stations in the same direction share their weight"""

    # 10 km east of the point (50, 8)
    EAST = 8 + 10 / (111.32 * np.cos(np.radians(50)))
    WEST = 8 - 10 / (111.32 * np.cos(np.radians(50)))

    def _df(self, **columns):
        time = datetime(2024, 1, 1)
        index = pd.MultiIndex.from_tuples(
            [(time, s) for s in "ABC"], names=["time", "station"]
        )
        return pd.DataFrame(
            {
                "effective_distance": [10.0, 10.0, 10.0],
                "distance": [10.0, 10.0, 10.0],
                "latitude": [50.0, 50.0, 50.0],
                "longitude": [self.EAST, self.EAST, self.WEST],
                **columns,
            },
            index=index,
        )

    def _ts(self):
        ts = MagicMock(spec=TimeSeries)
        ts.freq = "h"
        return ts

    def test_clustered_stations_share_their_weight(self):
        # Factors: 2 (east), 2 (east), 3 (west): weights 2/7, 2/7, 3/7
        df = self._df(temp=[0.0, 0.0, 7.0])
        result = angular_distance_weighting()(df, self._ts(), Point(50, 8, 100))
        assert result["temp"].iloc[0] == pytest.approx(3.0)

    def test_conditional_amounts_use_the_weights_of_all_stations(self):
        # Wet: B (2/7) and C (3/7). The amount uses these weights, not
        # weights of the wet stations alone (which would be equal)
        df = self._df(prcp=[0.0, 2.0, 4.0])
        result = angular_distance_weighting(conditional=["prcp"])(
            df, self._ts(), Point(50, 8, 100)
        )
        assert result["prcp"].iloc[0] == pytest.approx(16 / 5)

    def test_missing_values_change_the_factors(self):
        # Without A, B and C are opposite each other: equal weights
        df = self._df(temp=[np.nan, 0.0, 7.0])
        result = angular_distance_weighting()(df, self._ts(), Point(50, 8, 100))
        assert result["temp"].iloc[0] == pytest.approx(3.5)


class TestADWModelWeight:
    """Model data has a lower weight than observations"""

    EAST = TestADWDirections.EAST
    WEST = TestADWDirections.WEST

    def _df(self, sources, **columns):
        time = datetime(2024, 1, 1)
        index = pd.MultiIndex.from_tuples(
            [(time, s) for s in "AB"], names=["time", "station"]
        )
        source_columns = {f"{c}_source": sources for c in columns}
        return pd.DataFrame(
            {
                "effective_distance": [10.0, 10.0],
                "distance": [10.0, 10.0],
                "latitude": [50.0, 50.0],
                "longitude": [self.EAST, self.WEST],
                **columns,
                **source_columns,
            },
            index=index,
        )

    def _ts(self):
        ts = MagicMock(spec=TimeSeries)
        ts.freq = "h"
        return ts

    def _interpolate(self, df, **kwargs):
        return angular_distance_weighting(**kwargs)(df, self._ts(), Point(50, 8, 100))

    @pytest.mark.parametrize(
        "model_weight, expected", [(0.5, 40 / 3), (1.0, 15.0), (0.0, 10.0)]
    )
    def test_model_data_has_a_lower_weight(self, model_weight, expected):
        df = self._df(["dwd_hourly", "metno_forecast"], temp=[10.0, 20.0])
        result = self._interpolate(df, model_weight=model_weight)
        assert result["temp"].iloc[0] == pytest.approx(expected)

    def test_default_is_half_the_weight(self):
        df = self._df(["dwd_hourly", "metno_forecast"], temp=[10.0, 20.0])
        assert self._interpolate(df)["temp"].iloc[0] == pytest.approx(40 / 3)

    def test_combined_source_with_model_data_counts_as_model_data(self):
        df = self._df(["dwd_hourly", "dwd_hourly dwd_mosmix"], temp=[10.0, 20.0])
        result = self._interpolate(df, model_weight=0.5)
        assert result["temp"].iloc[0] == pytest.approx(40 / 3)

    def test_only_model_data_is_used_with_weight_zero(self):
        df = self._df(["dwd_hourly", "metno_forecast"], temp=[np.nan, 20.0])
        result = self._interpolate(df, model_weight=0.0)
        assert result["temp"].iloc[0] == pytest.approx(20.0)

    def test_without_sources_all_data_counts_alike(self):
        df = self._df(["dwd_hourly", "metno_forecast"], temp=[10.0, 20.0])
        df = df.drop(columns="temp_source")
        assert self._interpolate(df)["temp"].iloc[0] == pytest.approx(15.0)

    def test_conditional_occurrence_uses_the_model_weight(self):
        # Wet model station B has 1/3 of the weight: dry
        df = self._df(["dwd_hourly", "metno_forecast"], prcp=[0.0, 4.0])
        result = self._interpolate(df, conditional=["prcp"], model_weight=0.5)
        assert result["prcp"].iloc[0] == pytest.approx(0.0)
        result = self._interpolate(df, conditional=["prcp"], model_weight=1.0)
        assert result["prcp"].iloc[0] == pytest.approx(4.0)

    @pytest.mark.parametrize("model_weight", [-0.1, 1.5])
    def test_invalid_model_weight(self, model_weight):
        with pytest.raises(ValueError):
            angular_distance_weighting(model_weight=model_weight)
