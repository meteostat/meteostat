"""
Test TimeSeries functionality

The code is licensed under the MIT license.
"""

import pytest
import pandas as pd
from datetime import datetime
from meteostat.api.timeseries import TimeSeries
from meteostat.enumerations import Granularity, Parameter


class TestTimeSeriesCompleteness:
    """Test TimeSeries.completeness() method"""

    @pytest.fixture
    def stations_df(self):
        """Create a minimal stations DataFrame for testing."""
        return pd.DataFrame(
            {
                "name": ["Test"],
                "latitude": [50.0],
                "longitude": [8.0],
                "elevation": [100],
            },
            index=pd.Index(["TEST"], name="id"),
        )

    def test_completeness_with_none_start_returns_none(self, stations_df):
        """completeness() should return None when start is None"""
        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=None,
            start=None,
            end=None,
        )

        result = ts.completeness()
        assert result is None

    def test_completeness_with_none_end_returns_none(self, stations_df):
        """completeness() should return None when end is None"""
        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=None,
            start=datetime(2024, 1, 1),
            end=None,
        )

        result = ts.completeness()
        assert result is None

    def test_completeness_with_empty_df_and_no_dates(self, stations_df):
        """completeness() on empty DataFrame with no date bounds should return None"""
        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=pd.DataFrame(),
            start=None,
            end=None,
        )

        result = ts.completeness()
        assert result is None

    def test_completeness_with_parameter_and_no_dates(self, stations_df):
        """completeness(parameter) should return None with undefined date range"""
        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=None,
            start=None,
            end=None,
        )

        result = ts.completeness(Parameter.TEMP)
        assert result is None

    def test_completeness_target_length_guard(self, stations_df):
        """_target_length should protect against division by zero"""
        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=None,
            start=None,
            end=None,
        )

        target_length = ts._target_length
        assert target_length == 0

        result = ts.completeness()
        assert result is None

    def test_completeness_with_valid_dates_and_data(self, stations_df):
        """completeness() should work correctly with valid data and dates"""
        dates = pd.date_range("2024-01-01", periods=5, freq="D")
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * 5, dates, ["meteostat"] * 5],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: [20, 21, 22, 23, 24]}, index=index)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
            start=datetime(2024, 1, 1),
            end=datetime(2024, 1, 5),
        )

        result = ts.completeness(Parameter.TEMP)
        assert result == 1.0

    def test_completeness_partial_data(self, stations_df):
        """completeness() should calculate correct percentage with partial data"""
        dates = pd.date_range("2024-01-01", periods=10, freq="D")
        values = [20, 21, None, 23, None, None, 26, 27, 28, 29]
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * 10, dates, ["meteostat"] * 10],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: values}, index=index)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
            start=datetime(2024, 1, 1),
            end=datetime(2024, 1, 10),
        )

        result = ts.completeness(Parameter.TEMP)
        assert result is not None
        assert abs(result - 0.7) < 0.01

    def test_completeness_all_none_values(self, stations_df):
        """completeness() with all None values should return 0.0"""
        dates = pd.date_range("2024-01-01", periods=5, freq="D")
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * 5, dates, ["meteostat"] * 5],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: [None] * 5}, index=index)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
            start=datetime(2024, 1, 1),
            end=datetime(2024, 1, 5),
        )

        result = ts.completeness(Parameter.TEMP)
        assert result == 0.0

    @pytest.mark.parametrize(
        "start,end,missing,station_count,expected",
        [
            ("2024-01-01", "2024-12-31", 0, 1, 1.0),
            ("2024-01-01", "2024-12-31", 3, 1, 0.75),
            ("2024-02-01", "2024-02-29", 0, 1, 1.0),
            ("2023-12-01", "2024-02-29", 1, 1, 0.67),
            ("2024-01-15", "2024-03-15", 0, 1, 1.0),
            ("2024-01-01", "2024-12-31", 6, 2, 0.75),
        ],
    )
    def test_monthly_completeness(
        self, stations_df, start, end, missing, station_count, expected
    ):
        start = datetime.fromisoformat(start)
        end = datetime.fromisoformat(end)
        stations = pd.concat([stations_df] * station_count)
        stations.index = pd.Index([f"TEST{i}" for i in range(station_count)], name="id")
        dates = pd.date_range(start, end, freq="MS")
        index = pd.MultiIndex.from_product(
            [stations.index, dates, ["meteostat"]],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: 20.0}, index=index)
        df.iloc[:missing, 0] = float("nan")
        ts = TimeSeries(
            granularity=Granularity.MONTHLY,
            stations=stations,
            df=df,
            start=start,
            end=end,
            multi_station=station_count > 1,
        )

        assert ts.completeness(Parameter.TEMP) == expected
        assert ts.completeness() == expected

    @pytest.mark.parametrize(
        "start,end,months",
        [
            # Start late on the last day of the month before
            (datetime(2023, 12, 31, 23), datetime(2024, 3, 1), 3),
            # Start after midnight on a month start: that month is excluded
            (datetime(2024, 1, 1, 6), datetime(2024, 3, 1, 12), 2),
        ],
    )
    def test_monthly_completeness_start_with_time(
        self, stations_df, start, end, months
    ):
        dates = pd.date_range("2024-01-01", "2024-03-01", freq="MS")
        dates = dates[(dates >= start) & (dates <= end)]
        assert len(dates) == months
        index = pd.MultiIndex.from_product(
            [stations_df.index, dates, ["meteostat"]],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: 20.0}, index=index)
        ts = TimeSeries(
            granularity=Granularity.MONTHLY,
            stations=stations_df,
            df=df,
            start=start,
            end=end,
        )

        assert ts.completeness(Parameter.TEMP) == 1.0

    def test_monthly_completeness_without_month_start(self, stations_df):
        ts = TimeSeries(
            granularity=Granularity.MONTHLY,
            stations=stations_df,
            df=None,
            start=datetime(2024, 1, 15),
            end=datetime(2024, 1, 31),
        )

        assert ts.completeness(Parameter.TEMP) is None


class TestTimeSeriesStartEnd:
    """Test TimeSeries start/end preservation"""

    @pytest.fixture
    def stations_df(self):
        """Create a minimal stations DataFrame for testing."""
        return pd.DataFrame(
            {
                "name": ["Test"],
                "latitude": [50.0],
                "longitude": [8.0],
                "elevation": [100],
            },
            index=pd.Index(["TEST"], name="id"),
        )

    def test_start_end_preserved_with_empty_df(self, stations_df):
        """start/end should be preserved even when df is empty"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=pd.DataFrame(),
            start=start,
            end=end,
        )

        assert ts.start == start
        assert ts.end == end

    def test_start_end_preserved_with_none_df(self, stations_df):
        """start/end should be preserved even when df is None"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=None,
            start=start,
            end=end,
        )

        assert ts.start == start
        assert ts.end == end

    def test_start_end_from_df_when_not_provided(self, stations_df):
        """When not provided, start/end should fall back to df bounds"""
        dates = pd.date_range("2024-01-15", "2024-01-20", freq="D")
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * len(dates), dates, ["meteostat"] * len(dates)],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: range(len(dates))}, index=index)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
        )

        assert ts.start == datetime(2024, 1, 15)
        assert ts.end == datetime(2024, 1, 20)

    def test_explicit_start_end_override_df_bounds(self, stations_df):
        """Explicitly provided start/end should override df bounds"""
        dates = pd.date_range("2024-01-15", "2024-01-20", freq="D")
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * len(dates), dates, ["meteostat"] * len(dates)],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: range(len(dates))}, index=index)

        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
            start=start,
            end=end,
        )

        assert ts.start == start
        assert ts.end == end

    def test_completeness_with_empty_df_and_valid_range(self, stations_df):
        """completeness() should be 0.0 with empty df but valid range"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=pd.DataFrame(),
            start=start,
            end=end,
        )

        result = ts.completeness()
        assert result == 0.0

    def test_completeness_per_parameter_with_empty_df(self, stations_df):
        """completeness(parameter) should work with empty df and valid range"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=pd.DataFrame(),
            start=start,
            end=end,
        )

        result = ts.completeness(Parameter.TEMP)
        assert result == 0.0

    def test_target_length_with_preserved_dates(self, stations_df):
        """_target_length should work correctly with preserved start/end"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=pd.DataFrame(),
            start=start,
            end=end,
        )

        target = ts._target_length
        assert target == 31

    def test_fetch_fill_needs_start_end(self, stations_df):
        """fetch(fill=True) requires start/end to be set"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 5)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=None,
            start=start,
            end=end,
        )

        result = ts.fetch(fill=True)

        if result is not None:
            assert len(result) >= 5 or result.empty

    def test_no_data_still_tracks_requested_range(self, stations_df):
        """Even with no data found, should remember the requested time range"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 12, 31)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=None,
            start=start,
            end=end,
        )

        assert ts.start == start
        assert ts.end == end

        assert ts.completeness() == 0.0

    def test_partial_data_completeness_accurate(self, stations_df):
        """With partial data and explicit date range, completeness should be accurate"""
        start = datetime(2024, 1, 1)
        end = datetime(2024, 1, 31)

        dates = pd.date_range("2024-01-15", "2024-01-20", freq="D")
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * len(dates), dates, ["meteostat"] * len(dates)],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: range(len(dates))}, index=index)

        ts = TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
            start=start,
            end=end,
        )

        completeness = ts.completeness(Parameter.TEMP)
        expected = 6 / 31
        assert abs(completeness - round(expected, 2)) < 0.01

    @pytest.mark.parametrize(
        "granularity, freq, start, end, rows",
        [
            # The start's hour or day is over: its row isn't part of the range
            (
                Granularity.HOURLY,
                "1h",
                datetime(2024, 1, 1, 10, 20),
                datetime(2024, 1, 2, 10, 20),
                24,
            ),
            (
                Granularity.DAILY,
                "1D",
                datetime(2024, 1, 1, 10, 20),
                datetime(2024, 1, 8, 10, 20),
                7,
            ),
            # Both ends are part of the range
            (
                Granularity.HOURLY,
                "1h",
                datetime(2024, 1, 1, 10),
                datetime(2024, 1, 2, 10),
                25,
            ),
            (
                Granularity.DAILY,
                "1D",
                datetime(2024, 1, 1),
                datetime(2024, 1, 8, 23, 59),
                8,
            ),
        ],
    )
    def test_completeness_start_time_of_day(
        self, stations_df, granularity, freq, start, end, rows
    ):
        """A gap-free time series is complete whatever time of day it starts"""
        dates = pd.date_range("2024-01-01", "2024-01-10", freq=freq)
        dates = dates[(dates >= start) & (dates <= end)]
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * len(dates), dates, ["meteostat"] * len(dates)],
            names=["station", "time", "source"],
        )
        ts = TimeSeries(
            granularity=granularity,
            stations=stations_df,
            df=pd.DataFrame({Parameter.TEMP: [20.0] * len(dates)}, index=index),
            start=start,
            end=end,
        )

        assert len(dates) == rows
        assert ts._target_length == rows
        assert ts.completeness(Parameter.TEMP) == 1.0

    @pytest.mark.parametrize(
        "granularity, start, end",
        [
            (
                Granularity.HOURLY,
                datetime(2024, 1, 1, 10, 20),
                datetime(2024, 1, 1, 10, 50),
            ),
            (
                Granularity.DAILY,
                datetime(2024, 1, 1, 10),
                datetime(2024, 1, 1, 15),
            ),
        ],
    )
    def test_completeness_range_without_rows(
        self, stations_df, granularity, start, end
    ):
        """A range without a full hour or midnight is 0% complete"""
        ts = TimeSeries(
            granularity=granularity,
            stations=stations_df,
            df=None,
            start=start,
            end=end,
        )

        assert ts._target_length == 0
        assert ts.completeness(Parameter.TEMP) == 0.0
        assert ts.completeness() == 0.0

    @pytest.mark.parametrize(
        "granularity, rows",
        [
            (Granularity.HOURLY, 3652059 * 24),
            (Granularity.DAILY, 3652059),
            (Granularity.MONTHLY, 9999 * 12),
            (Granularity.ANNUAL, 9999),
        ],
    )
    def test_target_length_all_years(self, stations_df, granularity, rows):
        """Dates which pandas 2 can't represent may be used to get all data"""
        ts = TimeSeries(
            granularity=granularity,
            stations=stations_df,
            df=None,
            start=datetime.min,
            end=datetime.max,
        )

        assert ts._target_length == rows
        assert ts.completeness(Parameter.TEMP) == 0.0

    @pytest.mark.parametrize("months, expected", [(12, 1.0), (9, 0.75)])
    def test_completeness_normals(self, stations_df, months, expected):
        """Climate normals are complete if all twelve months have a value"""
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * months, range(1, months + 1), ["meteostat"] * months],
            names=["station", "time", "source"],
        )
        ts = TimeSeries(
            granularity=Granularity.NORMALS,
            stations=stations_df,
            df=pd.DataFrame({Parameter.TEMP: [20.0] * months}, index=index),
            start=datetime(1991, 1, 1),
            end=datetime(2020, 12, 31),
        )

        assert ts.completeness(Parameter.TEMP) == expected


class TestTimeSeriesValidate:
    """Test TimeSeries.validate() method"""

    @pytest.fixture
    def stations_df(self):
        return pd.DataFrame(
            {
                "name": ["Test"],
                "latitude": [50.0],
                "longitude": [8.0],
                "elevation": [100],
            },
            index=pd.Index(["TEST"], name="id"),
        )

    def _make_ts(self, stations_df, values, end=datetime(2024, 1, 3)):
        dates = pd.date_range("2024-01-01", periods=len(values), freq="D")
        index = pd.MultiIndex.from_arrays(
            [["TEST"] * len(values), dates, ["meteostat"] * len(values)],
            names=["station", "time", "source"],
        )
        df = pd.DataFrame({Parameter.TEMP: values}, index=index)
        return TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
            start=datetime(2024, 1, 1),
            end=end,
        )

    def test_validate_ignores_missing_values(self, stations_df):
        """Missing values must not fail validation of in-range data"""
        ts = self._make_ts(stations_df, [10.0, None, 12.0])
        assert ts.validate() is True

    def test_validate_ignores_filled_gaps(self, stations_df):
        """Rows added by fill=True for gaps must not fail validation"""
        ts = self._make_ts(stations_df, [10.0, 11.0, 12.0], end=datetime(2024, 1, 5))
        assert ts.validate() is True

    def test_validate_rejects_out_of_range_values(self, stations_df):
        """Present values outside the valid range still fail validation"""
        ts = self._make_ts(stations_df, [10.0, 999.0, 12.0])
        assert ts.validate() is False

    def test_validate_strict_validators_still_fail_on_missing(
        self, stations_df, monkeypatch
    ):
        """Validators without ignore_na keep failing on missing values"""
        from types import SimpleNamespace

        import meteostat.api.timeseries as timeseries_module
        from meteostat.core.validator import Validator

        spec = SimpleNamespace(
            validators=[
                Validator(lambda series: series > 0),
                lambda series, df, col: True,
            ]
        )
        monkeypatch.setattr(
            timeseries_module.parameter_service,
            "get_parameter",
            lambda parameter_id, granularity: spec,
        )
        ts = self._make_ts(stations_df, [10.0, None, 12.0])
        assert ts.validate() is False


class TestCompletenessMultipleSources:
    """Completeness must not count the same timestamp once per source"""

    @staticmethod
    def _ts(rows):
        stations_df = pd.DataFrame(
            {"latitude": [50.0], "longitude": [8.0], "elevation": [100]},
            index=pd.Index(["TEST"], name="id"),
        )
        index = pd.MultiIndex.from_tuples(rows, names=["station", "time", "source"])
        df = pd.DataFrame({"temp": [1.0] * len(rows)}, index=index)
        return TimeSeries(
            granularity=Granularity.DAILY,
            stations=stations_df,
            df=df,
            start=datetime(2024, 1, 1),
            end=datetime(2024, 1, 2),
        )

    def test_same_day_from_two_sources_counts_once(self):
        """One of two days present from two sources is 50% complete"""
        ts = self._ts(
            [
                ("TEST", pd.Timestamp("2024-01-01"), "ghcnd"),
                ("TEST", pd.Timestamp("2024-01-01"), "dwd_daily"),
            ]
        )

        assert ts.completeness(Parameter.TEMP) == 0.5
        assert ts.completeness() == 0.5

    def test_full_range_from_two_sources_is_not_above_one(self):
        """Both days present from two sources each is 100%, not 200%"""
        ts = self._ts(
            [
                ("TEST", pd.Timestamp("2024-01-01"), "ghcnd"),
                ("TEST", pd.Timestamp("2024-01-01"), "dwd_daily"),
                ("TEST", pd.Timestamp("2024-01-02"), "ghcnd"),
                ("TEST", pd.Timestamp("2024-01-02"), "dwd_daily"),
            ]
        )

        assert ts.completeness(Parameter.TEMP) == 1.0
        assert ts.completeness() == 1.0
