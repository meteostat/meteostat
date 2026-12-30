from datetime import date, datetime

import pandas as pd
import pytest

import meteostat as ms
from meteostat.core.data import data_service
from meteostat.enumerations import UnitSystem


def test_monthly(mock_monthly_fetch, mock_stations_database):
    """
    It returns a filtered DataFrame
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))
    df = ts.fetch()

    assert df is not None
    assert len(df) == 48
    assert df.iloc[0]["temp"] == 3.1


def test_monthly_open_period(mock_monthly_fetch, mock_stations_database):
    """
    It applies the start date without an end date and vice versa
    """
    split = datetime(2015, 1, 1)
    df = ms.monthly("10637", None, None).fetch()
    ts_since = ms.monthly("10637", split, None)
    since = ts_since.fetch()
    until = ms.monthly("10637", None, split).fetch()
    assert df is not None and since is not None and until is not None

    times = df.index
    assert 0 < len(since) < len(df) and 0 < len(until) < len(df)
    assert since.index.equals(times[times >= split])
    assert until.index.equals(times[times <= split])

    completeness = ts_since.completeness("temp")
    assert completeness is not None and completeness <= 1


@pytest.mark.parametrize("as_date", [False, True])
@pytest.mark.parametrize(
    "start, end, expected",
    [
        (None, None, [1, 2, 3]),
        (datetime(2024, 1, 2), None, [2, 3]),
        (None, datetime(2024, 1, 2), [1, 2]),
        (datetime(2024, 1, 2), datetime(2024, 1, 2), [2]),
        (datetime(2024, 1, 4), None, []),
    ],
)
def test_filter_time(start, end, expected, as_date):
    """
    It filters timestamps and plain dates, each side being optional
    """
    days = [date(2024, 1, day) for day in (1, 2, 3)]
    index = pd.Index(days, name="time", dtype=object)
    if not as_date:
        index = pd.DatetimeIndex(index, name="time")
    df = pd.DataFrame({"temp": [1, 2, 3]}, index=index)

    assert data_service.filter_time(df, start, end)["temp"].to_list() == expected


def test_monthly_none(mocker, empty_dataframe, mock_stations_database):
    """
    It returns None if provider returns an empty DataFrame
    """
    mocker.patch(
        "meteostat.providers.meteostat.monthly.fetch", return_value=empty_dataframe
    )
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))
    assert ts.fetch() is None


def test_monthly_count(mock_monthly_fetch, mock_stations_database):
    """
    It counts the non-NaN values for a parameter
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))

    # Count for specific parameter
    temp_count = ts.count("temp")
    assert temp_count > 0

    # Count for entire DataFrame
    total_count = ts.count()
    assert total_count >= temp_count


def test_monthly_completeness(mock_monthly_fetch, mock_stations_database):
    """
    It calculates completeness for parameters
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))

    # Completeness for specific parameter
    temp_completeness = ts.completeness("temp")
    assert isinstance(temp_completeness, float)
    assert 0 <= temp_completeness <= 1

    # Overall completeness
    overall_completeness = ts.completeness()
    assert isinstance(overall_completeness, float)
    assert 0 <= overall_completeness <= 1


def test_monthly_validate(mock_monthly_fetch, mock_stations_database):
    """
    It validates the time series data
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))

    # Validation should return a boolean
    is_valid = ts.validate()
    assert isinstance(is_valid, bool)


def test_monthly_fetch_with_sources(mock_monthly_fetch, mock_stations_database):
    """
    It includes source information in the DataFrame
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))
    df = ts.fetch(sources=True)

    assert df is not None
    # With sources=True, source columns are added (e.g., temp_source, prcp_source)
    source_cols = [col for col in df.columns if "_source" in col]
    assert len(source_cols) > 0


def test_monthly_fetch_with_fill(mock_monthly_fetch, mock_stations_database):
    """
    It fills missing rows when requested
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))
    df_filled = ts.fetch(fill=True)
    df_unfilled = ts.fetch(fill=False)

    assert df_filled is not None
    assert df_unfilled is not None
    # Filled DataFrame should have at least as many rows as unfilled
    assert len(df_filled) >= len(df_unfilled)


def test_monthly_fetch_with_units(mock_monthly_fetch, mock_stations_database):
    """
    It converts units when requested
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))

    # Get data in metric units (default)
    df_metric = ts.fetch(units=UnitSystem.METRIC)
    # Get data in imperial units
    df_imperial = ts.fetch(units=UnitSystem.IMPERIAL)

    assert df_metric is not None
    assert df_imperial is not None

    # Temperature values should differ between unit systems
    if "temp" in df_metric.columns and "temp" in df_imperial.columns:
        metric_temp = df_metric.iloc[0]["temp"]
        imperial_temp = df_imperial.iloc[0]["temp"]
        # Convert: F = C * 9/5 + 32
        expected_imperial = metric_temp * 9 / 5 + 32
        assert abs(imperial_temp - expected_imperial) < 1  # Allow for rounding


def test_monthly_length(mock_monthly_fetch, mock_stations_database):
    """
    It has a length property
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))

    # Length should be accessible and greater than 0
    assert len(ts) > 0


def test_monthly_parameters_property(mock_monthly_fetch, mock_stations_database):
    """
    It provides access to available parameters
    """
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))

    # Get parameters
    params = ts.parameters
    assert isinstance(params, list)
    assert len(params) > 0
    assert "temp" in params


def test_monthly_empty_property(
    mock_monthly_fetch, empty_dataframe, mocker, mock_stations_database
):
    """
    It has an empty property that reflects data availability
    """
    # Non-empty case
    ts = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))
    assert ts.empty is False

    # Empty case
    mocker.patch(
        "meteostat.providers.meteostat.monthly.fetch", return_value=empty_dataframe
    )
    ts_empty = ms.monthly("10637", datetime(2015, 1, 1), datetime(2018, 12, 31))
    assert ts_empty.empty is True
