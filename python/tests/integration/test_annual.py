from datetime import datetime
from importlib import import_module

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.core.providers import provider_service
from meteostat.enumerations import UnitSystem
from meteostat.utils.data import reshape_by_source


def _monthly(
    start: str, months: int, source: str = "dwd_monthly", **columns
) -> pd.DataFrame:
    """
    Monthly data as returned by the provider (indexed by time and source)
    """
    index = pd.date_range(start, periods=months, freq="MS", name="time")
    df = pd.DataFrame(index=index)
    for name, values in columns.items():
        df[name] = np.resize(np.asarray(values, dtype="float64"), months)
        df[f"{name}_source"] = source
    return reshape_by_source(df)


def _fetch(ts: ms.TimeSeries, **options) -> pd.DataFrame:
    """
    The data of a time series, which must not be empty
    """
    df = ts.fetch(**options)
    assert df is not None
    return df


@pytest.fixture
def mock_monthly(mocker, mock_stations_database):
    def patch(df):
        mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)

    return patch


def test_annual(mock_monthly_fetch, mock_stations_database):
    """
    It returns one row per year of the requested period
    """
    df = _fetch(ms.annual("10637", 2005, 2015))

    assert df.index.name == "time"
    assert list(df.index.year) == list(range(2005, 2016))
    assert all((df.index.month == 1) & (df.index.day == 1))


def test_annual_matches_monthly(mock_monthly_fetch, mock_stations_database):
    """
    It aggregates the monthly data of each year
    """
    monthly = _fetch(
        ms.monthly("10637", pd.Timestamp(2010, 1, 1), pd.Timestamp(2010, 12, 31))
    )
    row = _fetch(ms.annual("10637", 2010, 2010)).iloc[0]

    assert row["temp"] == pytest.approx(monthly["temp"].mean(), abs=0.051)
    assert row["prcp"] == pytest.approx(monthly["prcp"].sum(), abs=0.051)
    assert row["txmn"] == monthly["txmn"].min()
    assert row["txmx"] == monthly["txmx"].max()


def test_annual_aggregation(mock_monthly):
    """
    It uses means, totals and extremes depending on the parameter
    """
    values = list(range(1, 13))
    mock_monthly(
        _monthly(
            "2020-01-01",
            12,
            temp=values,
            txmn=values,
            txmx=values,
            prcp=values,
            pres=[1000 + v for v in values],
            tsun=[20000] * 12,
        )
    )
    row = _fetch(ms.annual("10637")).iloc[0]

    assert row["temp"] == 6.5
    assert row["txmn"] == 1
    assert row["txmx"] == 12
    assert row["prcp"] == 78
    assert row["pres"] == 1006.5
    # Exceeds the data type of monthly sunshine duration (UInt16)
    assert row["tsun"] == 240000


def test_annual_requires_all_months(mock_monthly):
    """
    A year only has a value if all twelve months do, per parameter
    """
    prcp = [10.0] * 24
    prcp[14] = np.nan  # March 2021
    mock_monthly(_monthly("2020-01-01", 27, temp=[5.0], prcp=[*prcp, 10, 10, 10]))
    df = _fetch(ms.annual("10637"))

    # 2022 has three months only
    assert list(df.index.year) == [2020, 2021]
    assert df["temp"].tolist() == [5.0, 5.0]
    assert df["prcp"].iloc[0] == 120
    assert pd.isna(df["prcp"].iloc[1])


@pytest.mark.parametrize(
    "now, last_year",
    [
        (datetime(2026, 12, 31), 2025),
        # December 2026 may still be incomplete
        (datetime(2027, 1, 7), 2025),
        (datetime(2027, 1, 8), 2026),
    ],
)
def test_annual_excludes_current_year(mocker, mock_monthly, now, last_year):
    """
    A year is left out until its data is complete, even if December already has a value
    """
    module = import_module("meteostat.api.annual")
    mocker.patch.object(module, "datetime", wraps=datetime).now.return_value = now
    mock_monthly(_monthly("2025-01-01", 24, temp=[5.0]))

    assert _fetch(ms.annual("10637")).index.year.max() == last_year


def test_annual_unsupported_parameters(mock_monthly):
    """
    Parameters without annual data are left out, as with other granularities
    """
    mock_monthly(_monthly("2020-01-01", 12, temp=[5.0]))
    ts = ms.annual(
        "10637", 2020, 2020, parameters=[ms.Parameter.TEMP, ms.Parameter.WSPD]
    )

    assert list(_fetch(ts).columns) == ["temp"]
    assert ts.completeness() == 1
    assert ms.annual("10637", parameters=[ms.Parameter.WSPD]).fetch() is None


def test_annual_none(mock_monthly, empty_dataframe):
    """
    It returns None without monthly data or complete years
    """
    mock_monthly(empty_dataframe)
    assert ms.annual("10637", 2005, 2015).fetch() is None

    mock_monthly(_monthly("2020-01-01", 11, temp=[5.0]))
    ts = ms.annual("10637", 2020, 2020)
    assert ts.fetch() is None
    assert ts.empty
    assert ts.completeness() == 0


def test_annual_open_period(mock_monthly):
    """
    Start and end are optional and independent of each other
    """
    mock_monthly(_monthly("2010-01-01", 60, temp=[5.0]))

    def years(*args):
        return list(_fetch(ms.annual("10637", *args)).index.year)

    assert years() == [2010, 2011, 2012, 2013, 2014]
    assert years(2013) == [2013, 2014]
    assert years(None, 2011) == [2010, 2011]


def test_annual_sources(mock_monthly):
    """
    It combines the sources of a year's months
    """
    mock_monthly(
        pd.concat(
            [
                _monthly("2020-01-01", 9, temp=[5.0]),
                _monthly("2020-10-01", 3, "climat", temp=[5.0]),
            ]
        )
    )
    ts = ms.annual("10637")
    df = _fetch(ts, sources=True)

    assert df["temp_source"].tolist() == ["dwd_monthly climat"]
    assert set(ts.providers) == {"dwd_monthly", "climat"}
    assert provider_service.get_source_priority("dwd_monthly climat") > 0


def test_annual_multiple_stations(mock_monthly_fetch, mock_stations_database):
    """
    It aggregates each station on its own
    """
    df = _fetch(ms.annual(["10637", "10635"], 2010, 2012))

    assert df.index.names == ["station", "time"]
    assert len(df) == 6


def test_annual_time_series(mock_monthly):
    """
    Completeness, frequency and filling work with years
    """
    gap = [5.0] * 36
    gap[18] = np.nan
    mock_monthly(_monthly("2020-01-01", 36, temp=gap))
    ts = ms.annual("10637", 2020, 2023)

    assert ts.freq == "1YS"
    assert ts.completeness("temp") == 0.5
    filled = _fetch(ts, fill=True)
    assert list(filled.index.year) == [2020, 2021, 2022, 2023]
    assert ts.validate()


def test_annual_units(mock_monthly):
    """
    It converts units
    """
    mock_monthly(_monthly("2020-01-01", 12, temp=[10.0], prcp=[25.4]))
    df = _fetch(ms.annual("10637"), units=UnitSystem.IMPERIAL)

    assert df["temp"].iloc[0] == 50
    assert df["prcp"].iloc[0] == pytest.approx(12, abs=0.01)


def test_annual_interpolate(mock_monthly_fetch, mock_stations_database):
    """
    It can be interpolated to a point
    """
    ts = ms.annual(["10637", "10635"], 2010, 2012)
    df = _fetch(ms.interpolate(ts, ms.Point(50.1, 8.6, 110)))

    assert df is not None
    assert list(df.index.year) == [2010, 2011, 2012]
    assert df["temp"].notna().all()


def test_annual_high_precipitation(mock_monthly):
    """
    Totals above the limit of monthly precipitation are kept (e.g. Cherrapunji)
    """
    mock_monthly(_monthly("2020-01-01", 12, prcp=[1300.0]))

    assert _fetch(ms.annual("42515"))["prcp"].tolist() == [15600]


def test_annual_parameters(mock_monthly):
    """
    Parameters without a value are empty columns, repeated ones are ignored
    """
    mock_monthly(_monthly("2020-01-01", 12, temp=[5.0]))
    ts = ms.annual("10637", 2020, 2020)

    assert _fetch(ts)["tsun"].isna().all()
    assert ts.completeness("tsun") == 0

    parameters = [ms.Parameter.TEMP, ms.Parameter.PRCP, ms.Parameter.TEMP]
    df = _fetch(ms.annual("10637", parameters=parameters))
    assert list(df.columns) == ["temp", "prcp"]


def test_annual_open_period_provider(mocker, mock_stations_database):
    """
    Providers always get a start and end, some can't do without
    """
    fetch = mocker.patch(
        "meteostat.providers.meteostat.monthly.fetch",
        return_value=_monthly("2020-01-01", 12, temp=[5.0]),
    )
    _fetch(ms.annual("10637"))

    request = fetch.call_args.args[0]
    assert request.start is not None
    assert request.end is not None
