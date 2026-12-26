"""
Test data module

The code is licensed under the MIT license.
"""

from unittest.mock import patch

import pytest
import pandas as pd
import numpy as np

from meteostat.utils.data import (
    aggregate_sources_by,
    safe_concat,
    stations_to_df,
    squash_df,
    fill_df,
    localize,
    reshape_by_source,
    aggregate_sources,
    enforce_freq,
    order_source_columns,
)
from meteostat.typing import Station
from meteostat.enumerations import Frequency


def _str_dtype_array(values: list):
    """Create a string array using str dtype if available (pandas 3.0+), else object"""
    try:
        arr = pd.array(values, dtype="str")
        # Verify it's actually str dtype (not object), pandas 3.0+ behaviour
        if arr.dtype == "object":
            return pd.array(values, dtype="object")
        return arr
    except (TypeError, AttributeError):
        return pd.array(values, dtype="object")


class TestSafeConcat:
    """Test safe_concat function"""

    def test_safe_concat_all_none(self):
        """Test that safe_concat returns None when all inputs are None"""
        result = safe_concat([None, None, None])
        assert result is None

    def test_safe_concat_single_dataframe(self):
        """Test concatenating a single DataFrame"""
        df = pd.DataFrame({"a": [1, 2, 3]})
        result = safe_concat([df])
        assert result is not None
        pd.testing.assert_frame_equal(result, df)

    def test_safe_concat_mixed_none_and_dataframes(self):
        """Test concatenating mix of None and DataFrames"""
        df1 = pd.DataFrame({"a": [1, 2]})
        df2 = pd.DataFrame({"a": [3, 4]})
        result = safe_concat([None, df1, None, df2, None])

        assert result is not None
        assert len(result) == 4
        assert list(result["a"]) == [1, 2, 3, 4]

    def test_safe_concat_axis_0_default(self):
        """Test that default axis is 0 (row concatenation)"""
        df1 = pd.DataFrame({"a": [1, 2]})
        df2 = pd.DataFrame({"a": [3, 4]})
        result = safe_concat([df1, df2])

        assert result is not None
        assert len(result) == 4

    def test_safe_concat_axis_1(self):
        """Test concatenation along axis=1 (columns)"""
        df1 = pd.DataFrame({"a": [1, 2]})
        df2 = pd.DataFrame({"b": [3, 4]})
        result = safe_concat([df1, df2], axis=1)

        assert result is not None
        assert list(result.columns) == ["a", "b"]
        assert len(result) == 2

    def test_safe_concat_empty_list(self):
        """Test that empty list returns None"""
        result = safe_concat([])
        assert result is None

    def test_safe_concat_kwargs_passthrough(self):
        """Test that additional kwargs are passed to pd.concat"""
        df1 = pd.DataFrame({"a": [1, 2]})
        df2 = pd.DataFrame({"a": [3, 4]})
        result = safe_concat([df1, df2], ignore_index=True)

        assert result is not None
        assert list(result.index) == [0, 1, 2, 3]

    def test_safe_concat_preserves_index(self):
        """Test that concat preserves index when ignore_index=False"""
        df1 = pd.DataFrame({"a": [1, 2]}, index=pd.Index([10, 20]))
        df2 = pd.DataFrame({"a": [3, 4]}, index=pd.Index([30, 40]))
        result = safe_concat([df1, df2])

        assert result is not None
        assert list(result.index) == [10, 20, 30, 40]

    def test_safe_concat_with_multiindex(self):
        """Test concatenation with MultiIndex DataFrames"""
        idx1 = pd.MultiIndex.from_tuples(
            [("a", 1), ("a", 2)], names=["letter", "number"]
        )
        df1 = pd.DataFrame({"value": [10, 20]}, index=idx1)

        idx2 = pd.MultiIndex.from_tuples(
            [("b", 1), ("b", 2)], names=["letter", "number"]
        )
        df2 = pd.DataFrame({"value": [30, 40]}, index=idx2)

        result = safe_concat([df1, df2])

        assert result is not None
        assert len(result) == 4
        assert result.index.names == ["letter", "number"]

    def test_safe_concat_with_none_values(self):
        """Test safe_concat with None values mixed into a list of provider DataFrames"""
        df1 = pd.DataFrame(
            {"temp": [20.0]},
            index=pd.MultiIndex.from_tuples(
                [("2024-01-01", "dwd_daily")], names=["time", "source"]
            ),
        )
        df2 = pd.DataFrame(
            {"temp": [21.0]},
            index=pd.MultiIndex.from_tuples(
                [("2024-01-02", "dwd_daily")], names=["time", "source"]
            ),
        )

        result = safe_concat([None, df1, None, df2, None])
        assert result is not None
        assert len(result) == 2

        result_none = safe_concat([None, None])
        assert result_none is None


class TestStationsToDf:
    """Test stations_to_df function"""

    def test_stations_to_df_single_station(self):
        """Test converting single station to DataFrame"""
        station = Station(
            id="12345",
            name="Test Station",
            country="DE",
            latitude=50.0,
            longitude=8.0,
            elevation=100,
            timezone="Europe/Berlin",
        )
        df = stations_to_df([station])

        assert len(df) == 1
        assert df.loc["12345", "name"] == "Test Station"
        assert df.loc["12345", "latitude"] == 50.0
        assert df.loc["12345", "longitude"] == 8.0

    def test_stations_to_df_multiple_stations(self):
        """Test converting multiple stations to DataFrame"""
        stations = [
            Station(
                id="12345",
                name="Station A",
                country="DE",
                latitude=50.0,
                longitude=8.0,
                elevation=100,
                timezone="Europe/Berlin",
            ),
            Station(
                id="54321",
                name="Station B",
                country="FR",
                latitude=48.5,
                longitude=2.5,
                elevation=200,
                timezone="Europe/Paris",
            ),
        ]
        df = stations_to_df(stations)

        assert len(df) == 2
        assert "12345" in df.index
        assert "54321" in df.index
        assert df.loc["12345", "country"] == "DE"
        assert df.loc["54321", "country"] == "FR"

    def test_stations_to_df_index(self):
        """Test that DataFrame is indexed by station ID"""
        station = Station(
            id="TEST01",
            name="Test",
            country="DE",
            latitude=0,
            longitude=0,
            elevation=0,
            timezone="UTC",
        )
        df = stations_to_df([station])

        assert df.index.name == "id"
        assert df.index[0] == "TEST01"

    def test_stations_to_df_columns(self):
        """Test that DataFrame has all required columns"""
        station = Station(
            id="12345",
            name="Test",
            country="DE",
            latitude=50.0,
            longitude=8.0,
            elevation=100,
            timezone="UTC",
        )
        df = stations_to_df([station])

        expected_columns = {
            "name",
            "country",
            "latitude",
            "longitude",
            "elevation",
            "timezone",
        }
        assert set(df.columns) == expected_columns

    def test_stations_to_df_empty_list_assertion(self):
        """Test that empty station list raises assertion"""
        with pytest.raises(AssertionError):
            stations_to_df([])

    def test_stations_to_df_invalid_type_assertion(self):
        """Test that non-Station objects raise assertion"""
        with pytest.raises(AssertionError):
            stations_to_df(["not a station"])  # type: ignore[arg-type]


class TestSquashDf:
    """Test squash_df function"""

    @patch("meteostat.utils.data.provider_service")
    def test_squash_df_basic(self, mock_provider_service):
        """Test basic DataFrame squashing"""
        mock_provider_service.get_source_priority.return_value = 1

        # Create test DataFrame with MultiIndex
        idx = pd.MultiIndex.from_tuples(
            [
                ("station1", "2020-01-01", "source1"),
                ("station1", "2020-01-02", "source1"),
            ],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({"temp": [20.0, 21.0]}, index=idx)

        result = squash_df(df, sources=False)

        assert len(result) == 2
        assert "source_prio" not in result.columns

    @patch("meteostat.utils.data.provider_service")
    def test_squash_df_with_sources(self, mock_provider_service):
        """Test DataFrame squashing with source columns"""
        mock_provider_service.get_source_priority.return_value = 1

        idx = pd.MultiIndex.from_tuples(
            [
                ("station1", "2020-01-01", "source1"),
            ],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({"temp": [20.0]}, index=idx)

        result = squash_df(df, sources=True)

        assert isinstance(result, pd.DataFrame)

    @patch("meteostat.utils.data.provider_service")
    def test_squash_df_multiple_sources(self, mock_provider_service):
        """Test DataFrame squashing with multiple sources for same data point"""

        # Mock priority: source2 > source1
        def get_priority(source):
            return 2 if source == "source2" else 1

        mock_provider_service.get_source_priority.side_effect = get_priority

        idx = pd.MultiIndex.from_tuples(
            [
                ("station1", "2020-01-01", "source1"),
                ("station1", "2020-01-01", "source2"),
            ],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({"temp": [20.0, 22.0]}, index=idx)

        result = squash_df(df, sources=False)

        # Should have single row for station1/2020-01-01
        assert len(result) == 1

    @patch("meteostat.utils.data.provider_service")
    def test_squash_df_with_str_dtype_source(self, mock_provider_service):
        """Test that squash_df handles str dtype source index (pandas 3.0+)"""
        mock_provider_service.get_source_priority.return_value = 100

        # Create DataFrame with str dtype source index level (pandas 3.0+)
        source_arr = _str_dtype_array(["dwd_daily", "dwd_daily"])
        idx = pd.MultiIndex.from_arrays(
            [
                ["station1", "station1"],
                pd.DatetimeIndex(["2024-01-01", "2024-01-02"]),
                source_arr,
            ],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({"temp": [20.0, 21.0], "prcp": [5.0, 3.0]}, index=idx)

        result = squash_df(df)

        assert isinstance(result, pd.DataFrame)
        assert len(result) == 2
        assert "temp" in result.columns


class TestFillDf:
    """Test fill_df function"""

    def test_fill_df_basic(self):
        """Test basic DataFrame filling"""
        idx = pd.MultiIndex.from_tuples(
            [
                ("station1", pd.Timestamp("2020-01-01")),
                ("station1", pd.Timestamp("2020-01-03")),
            ],
            names=["station", "time"],
        )
        df = pd.DataFrame({"temp": [20.0, 22.0]}, index=idx)

        result = fill_df(
            df,
            start=pd.Timestamp("2020-01-01"),
            end=pd.Timestamp("2020-01-03"),
            freq="D",
        )

        # Should have 3 rows for station1 (Jan 1, 2, 3)
        assert len(result) >= len(df)

    def test_fill_df_multiple_stations(self):
        """Test filling DataFrame with multiple stations"""
        idx = pd.MultiIndex.from_tuples(
            [
                ("station1", pd.Timestamp("2020-01-01")),
                ("station2", pd.Timestamp("2020-01-01")),
            ],
            names=["station", "time"],
        )
        df = pd.DataFrame({"temp": [20.0, 21.0]}, index=idx)

        result = fill_df(
            df,
            start=pd.Timestamp("2020-01-01"),
            end=pd.Timestamp("2020-01-02"),
            freq="D",
        )

        # Should have 4 rows (2 stations × 2 days)
        assert len(result) == 4

    @pytest.mark.parametrize(
        "start, end, freq, times",
        [
            # 1 January, 00:00 to 03:00 in India (UTC+05:30)
            (
                "2023-12-31 18:30",
                "2023-12-31 21:30",
                "1h",
                ["2023-12-31 19:00", "2023-12-31 20:00", "2023-12-31 21:00"],
            ),
            (
                "2024-01-01 12:00",
                "2024-01-04 12:00",
                "1D",
                ["2024-01-02", "2024-01-03", "2024-01-04"],
            ),
            (
                "2024-01-01 12:00",
                "2024-04-01",
                "1MS",
                ["2024-02-01", "2024-03-01", "2024-04-01"],
            ),
        ],
    )
    def test_fill_df_start_between_rows(self, start, end, freq, times):
        """Test that data is kept if the start isn't a full hour, day or month"""
        idx = pd.MultiIndex.from_product(
            [["station1"], pd.to_datetime([times[0], times[2]])],
            names=["station", "time"],
        )
        df = pd.DataFrame({"temp": [20.0, 22.0]}, index=idx)

        result = fill_df(
            df, start=pd.Timestamp(start), end=pd.Timestamp(end), freq=freq
        )

        expected = pd.DataFrame(
            {"temp": [20.0, np.nan, 22.0]},
            index=pd.MultiIndex.from_product(
                [["station1"], pd.to_datetime(times)], names=["station", "time"]
            ),
        )
        pd.testing.assert_frame_equal(result, expected, check_freq=False)


class TestLocalize:
    """Test localize function"""

    @staticmethod
    def _create_df(tz=None):
        """Create test DataFrame with optional timezone."""
        dates = pd.date_range(start="2024-01-01", periods=3, freq="h", tz=tz)
        index = pd.MultiIndex.from_arrays(
            [["STATION"] * 3, dates], names=["station", "time"]
        )
        return pd.DataFrame({"temp": [1.0, 2.0, 3.0]}, index=index)

    def test_localize_naive_to_local(self):
        """Test localizing naive datetime to local timezone"""
        # Create a naive datetime (without timezone info)
        idx = pd.MultiIndex.from_tuples(
            [
                ("station1", pd.Timestamp("2020-01-01 00:00")),
            ],
            names=["station", "time"],
        )
        df = pd.DataFrame({"temp": [20.0]}, index=idx)

        result = localize(df, "Europe/Berlin")

        # The time should be converted to Berlin timezone
        assert str(result.index.get_level_values("time")[0].tz) == "Europe/Berlin"

    def test_localize_preserves_data(self):
        """Test that localize preserves data values"""
        # Create a naive datetime
        idx = pd.MultiIndex.from_tuples(
            [
                ("station1", pd.Timestamp("2020-01-01 00:00")),
            ],
            names=["station", "time"],
        )
        df = pd.DataFrame({"temp": [20.0]}, index=idx)

        result = localize(df, "Europe/London")

        assert result.loc[("station1", slice(None)), "temp"].values[0] == 20.0

    def test_localize_naive_to_timezone(self):
        """localize() should work with naive (UTC) data"""
        df = self._create_df(tz=None)

        result = localize(df, "Europe/Berlin")

        time_index = result.index.get_level_values("time")
        assert hasattr(time_index, "tz")
        assert str(time_index.tz) == "Europe/Berlin"

    def test_localize_already_utc_to_other_timezone(self):
        """localize() should handle already UTC-aware data"""
        df = self._create_df(tz="UTC")

        result = localize(df, "Europe/Berlin")

        time_index = result.index.get_level_values("time")
        assert hasattr(time_index, "tz")
        assert str(time_index.tz) == "Europe/Berlin"

    def test_localize_from_other_timezone(self):
        """localize() should handle data from other timezones"""
        df = self._create_df(tz="America/New_York")

        result = localize(df, "Europe/Berlin")

        time_index = result.index.get_level_values("time")
        assert hasattr(time_index, "tz")
        assert str(time_index.tz) == "Europe/Berlin"

    def test_localize_preserves_actual_time(self):
        """Timezone conversion should preserve the actual point in time"""
        df = self._create_df(tz="UTC")

        result = localize(df, "Europe/Berlin")

        original_times = df.index.get_level_values("time")
        converted_times = result.index.get_level_values("time")

        first_original_utc = original_times[0]
        first_converted_utc = converted_times[0].tz_convert("UTC")

        assert first_original_utc == first_converted_utc

    def test_localize_est_to_utc(self):
        """EST to UTC conversion should work correctly"""
        df = self._create_df(tz="US/Eastern")

        result = localize(df, "UTC")

        converted_times = result.index.get_level_values("time")
        first_time = converted_times[0]

        assert first_time.hour == 5

    def test_localize_multiple_datetimes_naive(self):
        """localize() should work with multiple different naive datetimes"""
        dates = pd.date_range("2024-01-01", periods=10, freq="D")
        index = pd.MultiIndex.from_arrays(
            [["STATION"] * 10, dates], names=["station", "time"]
        )
        df = pd.DataFrame({"temp": range(10)}, index=index)

        result = localize(df, "Europe/London")

        time_index = result.index.get_level_values("time")
        assert hasattr(time_index, "tz")
        assert str(time_index.tz) == "Europe/London"
        assert len(result) == 10

    def test_localize_midnight_handling_utc_to_berlin(self):
        """Midnight conversions should work correctly"""
        dates = pd.date_range("2024-01-01 00:00:00", periods=3, freq="h", tz="UTC")
        index = pd.MultiIndex.from_arrays(
            [["STATION"] * 3, dates], names=["station", "time"]
        )
        df = pd.DataFrame({"temp": [1, 2, 3]}, index=index)

        result = localize(df, "Europe/Berlin")

        converted_times = result.index.get_level_values("time")
        first_berlin_time = converted_times[0]

        assert first_berlin_time.hour == 1
        assert first_berlin_time.day == 1

    def test_localize_summer_time_handling(self):
        """DST/Summer time transitions should be handled correctly"""
        dates = pd.date_range("2024-07-01 12:00:00", periods=3, freq="h", tz="UTC")
        index = pd.MultiIndex.from_arrays(
            [["STATION"] * 3, dates], names=["station", "time"]
        )
        df = pd.DataFrame({"temp": [20, 21, 22]}, index=index)

        result = localize(df, "Europe/Berlin")

        converted_times = result.index.get_level_values("time")
        first_berlin_time = converted_times[0]

        assert first_berlin_time.hour == 14

    def test_localize_idempotent_same_timezone(self):
        """Converting to the same timezone should be idempotent"""
        df = self._create_df(tz="Europe/Berlin")

        result = localize(df, "Europe/Berlin")

        time_index = result.index.get_level_values("time")
        assert hasattr(time_index, "tz")
        assert str(time_index.tz) == "Europe/Berlin"

        assert df.equals(result)

    def test_localize_roundtrip_conversion(self):
        """Converting to another timezone and back should preserve original"""
        df_original = self._create_df(tz="UTC")

        df_berlin = localize(df_original, "Europe/Berlin")
        df_back = localize(df_berlin, "UTC")

        original_times = df_original.index.get_level_values("time")
        back_times_index = df_back.index.get_level_values("time")
        # Both should have tz attribute since we've localized them
        back_times = back_times_index.tz_convert("UTC")  # type: ignore[union-attr]

        assert (original_times == back_times).all()


class TestReshapeBySource:
    """Test reshape_by_source function"""

    def test_reshape_by_source_basic(self):
        """Test basic source reshaping"""
        df = pd.DataFrame(
            {
                "temp": [20.0, 21.0],
                "temp_source": ["source1", "source2"],
                "time": [pd.Timestamp("2020-01-01"), pd.Timestamp("2020-01-02")],
            }
        )
        df = df.set_index("time")

        result = reshape_by_source(df)

        assert isinstance(result, pd.DataFrame)
        assert "temp" in result.columns

    def test_reshape_by_source_multiple_columns(self):
        """Test reshaping with multiple data columns"""
        df = pd.DataFrame(
            {
                "temp": [20.0, 21.0],
                "temp_source": ["source1", "source2"],
                "prcp": [10.0, 5.0],
                "prcp_source": ["source1", "source1"],
                "time": [pd.Timestamp("2020-01-01"), pd.Timestamp("2020-01-02")],
            }
        )
        df = df.set_index("time")

        result = reshape_by_source(df)

        assert isinstance(result, pd.DataFrame)
        assert len(result) > 0

    def test_reshape_by_source_with_str_dtype(self):
        """Test that reshape_by_source handles str dtype source columns (pandas 3.0+)"""
        # In pandas 3.0+, pd.read_csv returns str dtype for string columns
        source_arr = _str_dtype_array(["dwd_daily", "dwd_daily"])
        df = pd.DataFrame(
            {
                "temp": [20.0, 21.0],
                "temp_source": source_arr,
                "prcp": [10.0, 5.0],
                "prcp_source": source_arr.copy(),
            },
            index=pd.DatetimeIndex(["2024-01-01", "2024-01-02"], name="time"),
        )

        result = reshape_by_source(df)

        assert isinstance(result, pd.DataFrame)
        assert "temp" in result.columns
        assert "prcp" in result.columns
        assert "source" in result.index.names
        assert len(result) == 2


class TestAggregateeSources:
    """Test aggregate_sources function"""

    def test_aggregate_sources_single(self):
        """Test aggregating single source"""
        series = pd.Series(["source1"])
        result = aggregate_sources(series)
        assert result == "source1"

    def test_aggregate_sources_multiple(self):
        """Test aggregating multiple sources"""
        series = pd.Series(["source1 source2", "source1"])
        result = aggregate_sources(series)
        # source1 appears 2 times, source2 appears 1 time
        assert result.startswith("source1")

    def test_aggregate_sources_with_nan(self):
        """Test aggregating sources with NaN"""
        series = pd.Series(["source1", np.nan, "source2"])
        result = aggregate_sources(series)
        assert "source1" in result
        assert "source2" in result

    def test_aggregate_sources_frequency_order(self):
        """Test that aggregation orders by frequency"""
        series = pd.Series(["a b c", "a b", "a"])
        result = aggregate_sources(series)
        # 'a' appears 3 times, 'b' appears 2, 'c' appears 1
        parts = result.split()
        assert parts[0] == "a"
        assert parts[1] == "b"
        assert parts[2] == "c"


class TestEnforceFreq:
    """Test enforce_freq function"""

    def test_enforce_freq_daily(self):
        """Test enforcing daily frequency"""
        idx = pd.DatetimeIndex(
            [
                "2020-01-01",
                "2020-01-02",
                "2020-01-03",
            ],
            name="time",
        )
        df = pd.DataFrame({"temp": [20.0, 21.0, 22.0]}, index=idx)

        result = enforce_freq(df, Frequency.DAILY)

        assert len(result) >= 1

    def test_enforce_freq_hourly(self):
        """Test enforcing hourly frequency"""
        idx = pd.DatetimeIndex(
            [
                "2020-01-01 00:00",
                "2020-01-01 01:00",
                "2020-01-01 02:00",
            ],
            name="time",
        )
        df = pd.DataFrame({"temp": [20.0, 21.0, 22.0]}, index=idx)

        result = enforce_freq(df, Frequency.HOURLY)

        assert len(result) >= 1

    def test_enforce_freq_hourly_picks_reading_closest_to_boundary(self):
        """
        Sub-hourly readings should be assigned to the hour whose boundary
        they precede (closed="right", label="right"), not the hour they
        fall after.
        """
        idx = pd.DatetimeIndex(
            [
                "2020-01-01 00:20",
                "2020-01-01 00:50",
                "2020-01-01 01:20",
            ],
            name="time",
        )
        df = pd.DataFrame({"wdir": [210.0, 200.0, 220.0]}, index=idx)

        result = enforce_freq(df, Frequency.HOURLY)

        # The 00:20 and 00:50 readings both precede the 01:00 boundary, so
        # the most recent of the two (00:50) is reported for 01:00.
        assert result.loc["2020-01-01 01:00", "wdir"] == 200.0
        # The 01:20 reading precedes the 02:00 boundary.
        assert result.loc["2020-01-01 02:00", "wdir"] == 220.0

    def test_enforce_freq_hourly_does_not_mix_columns_across_timestamps(self):
        """
        GHCNh/METAR report different parameters at different sub-hourly
        timestamps within the same hour (e.g. pressure only on the hour,
        wind only at :20/:50). Resampling must not stitch together values
        from different observation times into a single row.
        """
        idx = pd.DatetimeIndex(
            [
                "2020-01-01 00:00",
                "2020-01-01 00:20",
                "2020-01-01 00:50",
                "2020-01-01 01:00",
            ],
            name="time",
        )
        df = pd.DataFrame(
            {
                "pres": [1003.6, None, None, 1003.9],
                "wdir": [None, 210.0, 200.0, None],
            },
            index=idx,
        )

        result = enforce_freq(df, Frequency.HOURLY)

        # The hour labeled 01:00 covers (00:00, 01:00]: pressure comes from
        # the 01:00 reading itself, wind from the closest preceding reading
        # (00:50) -- not an arbitrary early reading from 00:20.
        assert result.loc["2020-01-01 01:00", "pres"] == 1003.9
        assert result.loc["2020-01-01 01:00", "wdir"] == 200.0


class TestOrderSourceColumns:
    """Test order_source_columns function"""

    def test_order_source_columns_basic(self):
        """Test basic source column ordering"""
        columns = pd.Index(["temp", "temp_source", "prcp", "prcp_source"])
        result = order_source_columns(columns)

        assert result == ["temp", "temp_source", "prcp", "prcp_source"]

    def test_order_source_columns_single(self):
        """Test ordering with single source column"""
        columns = pd.Index(["temp", "temp_source"])
        result = order_source_columns(columns)

        assert result == ["temp", "temp_source"]

    def test_order_source_columns_with_gaps(self):
        """Test ordering when some columns have source and others don't"""
        columns = pd.Index(["temp", "temp_source", "prcp"])
        result = order_source_columns(columns)

        # Should interleave with missing sources
        assert "temp" in result
        assert "temp_source" in result
        assert "prcp" in result

    def test_order_source_columns_unordered(self):
        """Test ordering of unordered columns"""
        columns = pd.Index(["prcp_source", "temp_source", "prcp", "temp"])
        result = order_source_columns(columns)

        # Should interleave values and sources
        # Either [temp, temp_source, prcp, prcp_source] or [prcp, prcp_source, temp, temp_source]
        # Main requirement is that each value column is followed by its source
        assert len(result) == 4


class TestAggregateSourcesBy:
    """``aggregate_sources_by()`` equals a groupby with ``aggregate_sources()``"""

    def test_matches_groupby_agg(self):
        df = pd.DataFrame(
            {
                "key": ["a", "a", "a", "b", "b", "c"],
                "temp_source": ["dwd", "dwd metar", None, "isd", np.nan, None],
                "prcp_source": ["x y", "y", "y x", "z", "z", "q"],
            }
        )
        columns = ["temp_source", "prcp_source"]

        result = aggregate_sources_by(df, "key", columns)
        expected = df.groupby("key")[columns].agg(aggregate_sources)

        pd.testing.assert_frame_equal(result, expected)
        # Ties keep their order of appearance; missing values are skipped
        assert result.loc["a", "temp_source"] == "dwd metar"
        assert result.loc["a", "prcp_source"] == "y x"
        assert result.loc["c", "temp_source"] == ""

    def test_index_levels(self):
        index = pd.MultiIndex.from_tuples(
            [("S1", 1), ("S1", 1), ("S2", 1)], names=["station", "time"]
        )
        df = pd.DataFrame({"temp_source": ["a", "b b", "c"]}, index=index)

        result = aggregate_sources_by(df, ["station", "time"], ["temp_source"])

        assert result.index.names == ["station", "time"]
        assert result["temp_source"].tolist() == ["b a", "c"]
