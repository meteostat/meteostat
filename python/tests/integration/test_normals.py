import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.enumerations import UnitSystem
from meteostat.core.providers import provider_service


def test_normals(mock_monthly_fetch, mock_stations_database):
    """
    It returns a filtered DataFrame
    """
    ts = ms.normals("10637", 2005, 2015)
    df = ts.fetch()

    assert df is not None
    assert len(df) == 12
    assert df.iloc[0]["temp"] == 2.3


def test_normals_none(mocker, empty_dataframe, mock_stations_database):
    """
    It returns None if provider returns an empty DataFrame
    """
    mocker.patch(
        "meteostat.providers.meteostat.monthly.fetch", return_value=empty_dataframe
    )
    ts = ms.normals("10637", 2005, 2015)
    assert ts.fetch() is None


def test_normals_count(mock_monthly_fetch, mock_stations_database):
    """
    It counts the non-NaN values for a parameter
    """
    ts = ms.normals("10637", 2005, 2015)

    # Count for specific parameter
    temp_count = ts.count("temp")
    assert temp_count > 0

    # Count for entire DataFrame
    total_count = ts.count()
    assert total_count >= temp_count


def test_normals_completeness(mock_monthly_fetch, mock_stations_database):
    """
    It calculates completeness for parameters
    """
    ts = ms.normals("10637", 2005, 2015)

    # Completeness for specific parameter
    temp_completeness = ts.completeness("temp")
    assert isinstance(temp_completeness, float)
    assert 0 <= temp_completeness <= 1

    # Overall completeness
    overall_completeness = ts.completeness()
    assert isinstance(overall_completeness, float)
    assert 0 <= overall_completeness <= 1


def test_normals_validate(mock_monthly_fetch, mock_stations_database):
    """
    It validates the time series data
    """
    ts = ms.normals("10637", 2005, 2015)

    # Validation should return a boolean
    is_valid = ts.validate()
    assert isinstance(is_valid, bool)


def test_normals_fetch_with_sources(mock_monthly_fetch, mock_stations_database):
    """
    It includes source information in the DataFrame
    """
    ts = ms.normals("10637", 2005, 2015)
    df = ts.fetch(sources=True)

    assert df is not None
    # With sources=True, source columns are added (e.g., temp_source, prcp_source)
    source_cols = [col for col in df.columns if "_source" in col]
    assert len(source_cols) > 0


def test_normals_fetch_with_units(mock_monthly_fetch, mock_stations_database):
    """
    It converts units when requested
    """
    ts = ms.normals("10637", 2005, 2015)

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


def test_normals_length(mock_monthly_fetch, mock_stations_database):
    """
    It has a length property
    """
    ts = ms.normals("10637", 2005, 2015)

    # Length should be accessible and greater than 0
    assert len(ts) > 0


def test_normals_parameters_property(mock_monthly_fetch, mock_stations_database):
    """
    It provides access to available parameters
    """
    ts = ms.normals("10637", 2005, 2015)

    # Get parameters
    params = ts.parameters
    assert isinstance(params, list)
    assert len(params) > 0
    assert "temp" in params


def test_normals_column_order(mock_monthly_fetch, mock_stations_database):
    """
    It preserves the documented/default parameter column order
    """
    import meteostat as ms
    from meteostat.api.monthly import DEFAULT_PARAMETERS

    ts = ms.normals("10637", 2005, 2015)
    df = ts.fetch()

    assert df is not None
    expected = [str(p) for p in DEFAULT_PARAMETERS if str(p) in df.columns]
    assert list(df.columns) == expected


def test_normals_empty_property(
    mock_monthly_fetch, empty_dataframe, mocker, mock_stations_database
):
    """
    It has an empty property that reflects data availability
    """
    # Non-empty case
    ts = ms.normals("10637", 2005, 2015)
    assert ts.empty is False

    # Empty case
    mocker.patch(
        "meteostat.providers.meteostat.monthly.fetch", return_value=empty_dataframe
    )
    ts_empty = ms.normals("10637", 2005, 2015)
    assert ts_empty.empty is True


def test_normals_providers(mock_monthly_fetch, mock_stations_database):
    """
    It labels sources the same way as other granularities
    """
    ts = ms.normals("10637", 1961, 2020)
    sources = ts._df.index.get_level_values("source").unique()

    assert ts.providers
    assert all(provider_service.get_provider(p) for p in ts.providers)
    assert all(len(s.split()) == len(set(s.split())) for s in sources)


def test_normals_aggregation(mocker, df_monthly, mock_stations_database):
    """
    Each month is the mean of its monthly values (NaN with more than
    max_missing missing values), txmx the maximum and txmn the minimum
    """
    df = df_monthly.copy()
    times = df.index.get_level_values("time")
    # Remove four of the ten January temperatures of 2006-2015: more than
    # max_missing (3), so January's temp is NaN
    january = (times.month == 1) & (times.year >= 2006) & (times.year <= 2009)
    df.loc[january, "temp"] = np.nan
    mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)

    result = ms.normals("10637", 2006, 2015).fetch()
    assert result is not None

    period = df[(times.year >= 2006) & (times.year <= 2015)]
    months = period.index.get_level_values("time").month
    for month in range(1, 13):
        values = period[months == month]
        if month == 1:
            assert pd.isna(result.loc[1, "temp"])
        else:
            assert result.loc[month, "temp"] == pytest.approx(
                values["temp"].mean(), abs=0.051
            )
        assert result.loc[month, "txmx"] == pytest.approx(values["txmx"].max())
        assert result.loc[month, "txmn"] == pytest.approx(values["txmn"].min())


@pytest.mark.parametrize(
    "parameters", [[ms.Parameter.TEMP], [ms.Parameter.TEMP, ms.Parameter.PRCP]]
)
def test_normals_missing_years(mocker, mock_stations_database, parameters):
    """Missing years count separately for each calendar month and parameter."""
    # No rows in 2018. January 2019 only exists when requesting precipitation.
    times = pd.to_datetime(["2019-01-01", "2019-02-01", "2020-01-01", "2020-02-01"])
    df = pd.DataFrame(
        {"temp": [np.nan, 4.0, 2.0, 6.0], "prcp": [10.0, 20.0, 30.0, 40.0]},
        index=pd.MultiIndex.from_product([times, ["ghcnd"]], names=["time", "source"]),
    )
    if ms.Parameter.PRCP not in parameters:
        df = df[["temp"]].dropna()
    mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)

    result = ms.normals(
        "10637", 2018, 2020, parameters=parameters, max_missing=1
    ).fetch()
    assert result is not None
    assert 1 not in result["temp"].dropna().index
    assert result.loc[2, "temp"] == 5.0
    if ms.Parameter.PRCP in parameters:
        assert result.loc[1, "prcp"] == 20.0


def _limited(df, first, last):
    """Only the data between two years"""
    years = df.index.get_level_values("time").year
    return df[(years >= first) & (years <= last)]


def test_normals_default_period(mock_monthly_fetch, mock_stations_database):
    """Without a period, it's the current one if there's enough data"""
    ts = ms.normals("10637")
    assert (ts.start.year, ts.end.year) == (1991, 2020)
    pd.testing.assert_frame_equal(ts.fetch(), ms.normals("10637", 1991, 2020).fetch())


def test_normals_of_a_closed_station(mocker, df_monthly, mock_stations_database):
    """Without a period, it's an earlier one for closed stations"""
    df = _limited(df_monthly, 1961, 2002)
    fetch = mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
    ts = ms.normals("10637")
    calls = fetch.call_count

    assert (ts.start.year, ts.end.year) == (1971, 2000)
    expected = ms.normals("10637", 1971, 2000)
    pd.testing.assert_frame_equal(ts.fetch(sources=True), expected.fetch(sources=True))
    assert (ts.start, ts.end) == (expected.start, expected.end)
    # 1991-2020, 1981-2010 and 1971-2000
    assert calls == 3
    # An explicit period is never replaced
    assert "temp" not in ms.normals("10637", 1991, 2020).fetch().columns


@pytest.mark.parametrize(
    "period,expected",
    [({"start": 1961}, (1961, 2020)), ({"end": 2005}, (1991, 2005))],
)
def test_normals_half_open_period(
    mock_monthly_fetch, mock_stations_database, period, expected
):
    ts = ms.normals("10637", **period)
    assert (ts.start.year, ts.end.year) == expected


@pytest.mark.parametrize(
    "gap,max_missing,expected",
    [
        (6, None, (1991, 2020)),
        (7, None, (1981, 2010)),
        (6, 3, (1971, 2000)),
    ],
)
def test_normals_of_a_station_with_a_gap(
    mocker, df_monthly, mock_stations_database, gap, max_missing, expected
):
    """By default, 80 % of the years are enough: a gap doesn't lead to an older period"""
    years = df_monthly.index.get_level_values("time").year
    last = 2013 if gap == 7 else 2006
    df = df_monthly[(years <= last - gap) | (years > last)]
    mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
    options = {} if max_missing is None else {"max_missing": max_missing}
    ts = ms.normals("10637", **options)
    assert (ts.start.year, ts.end.year) == expected


@pytest.mark.parametrize(
    "temp_gap,prcp_gap,prcp_start,expected",
    [
        # Only 1971-2000 has both, a later period would lack one of them
        ((2001, 2006), (2001, 2007), 1961, (1971, 2000)),
        ((2001, 2007), (2001, 2006), 1961, (1971, 2000)),
        # A later period has both as well
        ((2001, 2006), (2001, 2006), 1961, (1991, 2020)),
        ((2001, 2006), (2008, 2014), 1961, (1981, 2010)),
        # No period has both
        ((2001, 2006), (2001, 2007), 1995, (1991, 2020)),
    ],
)
def test_normals_keep_main_parameters(
    mocker, df_monthly, mock_stations_database, temp_gap, prcp_gap, prcp_start, expected
):
    """A later period isn't used at the cost of temperature or precipitation"""
    years = df_monthly.index.get_level_values("time").year
    df = df_monthly.copy()
    df.loc[(years >= temp_gap[0]) & (years <= temp_gap[1]), "temp"] = None
    df.loc[(years >= prcp_gap[0]) & (years <= prcp_gap[1]), "prcp"] = None
    df.loc[years < prcp_start, "prcp"] = None
    mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
    ts = ms.normals("10637")
    assert (ts.start.year, ts.end.year) == expected
    explicit = ms.normals("10637", *expected)
    pd.testing.assert_frame_equal(ts.fetch(), explicit.fetch())


def test_normals_keep_temperature(mocker, df_monthly, mock_stations_database):
    """Without a period with both, temperature isn't given up for precipitation"""
    years = df_monthly.index.get_level_values("time").year
    df = df_monthly.copy()
    df.loc[years > 1995, "temp"] = None
    df.loc[years <= 1995, "prcp"] = None
    mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
    ts = ms.normals("10637")
    # 1971-2000 lacks five years, 1961-1990 none
    assert (ts.start.year, ts.end.year) == (1971, 2000)
    result = ts.fetch()
    assert result is not None and result["temp"].notna().all()


def test_normals_only_with_more_missing_years(
    mocker, df_monthly, mock_stations_database
):
    """Three missing years wouldn't lead to any period: the latest one is used"""
    times = df_monthly.index.get_level_values("time")
    df = df_monthly[times.year % 6 != 0].copy()
    df["prcp"] = None
    mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
    parameters = [ms.Parameter.TEMP, ms.Parameter.PRCP]
    ts = ms.normals("10637", parameters=parameters)
    assert (ts.start.year, ts.end.year) == (1991, 2020)
    strict = ms.normals("10637", parameters=parameters, max_missing=3)
    assert strict.fetch() is None


def test_normals_of_some_months(mocker, df_monthly, mock_stations_database):
    """No period has normals for all months: it's the latest one with some"""
    times = df_monthly.index.get_level_values("time")
    df = df_monthly[times.month <= 6]
    mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
    ts = ms.normals("10637")
    assert (ts.start.year, ts.end.year) == (1991, 2020)


def test_normals_without_any_data(mocker, empty_dataframe, mock_stations_database):
    mocker.patch(
        "meteostat.providers.meteostat.monthly.fetch", return_value=empty_dataframe
    )
    ts = ms.normals("10637")
    assert ts.empty
    assert (ts.start.year, ts.end.year) == (1991, 2020)


def test_normals_default_period_with_daily_data(mocker, mock_stations_database):
    """Requests of daily data are limited to 30 years: one for each period"""
    index = pd.MultiIndex.from_product(
        [pd.date_range("1955-01-01", "1993-12-31"), ["dwd_daily"]],
        names=["time", "source"],
    )
    df = pd.DataFrame({"temp": 10.0, "prcp": 1.0}, index=index)
    mocker.patch("meteostat.providers.meteostat.daily.fetch", return_value=df)
    ts = ms.normals(
        "10637",
        parameters=[ms.Parameter.TEMP, ms.Parameter.PRCP],
        providers=[ms.Provider.MONTHLY_DERIVED],
    )
    assert (ts.start.year, ts.end.year) == (1961, 1990)
    df = ts.fetch()
    assert df is not None
    assert df["temp"].tolist() == [10.0] * 12
