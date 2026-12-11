"""
Test real-time observations in hourly time series

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta

import pandas as pd
import pytest

import meteostat as ms
from meteostat.core.data import DataService
from meteostat.providers.meteostat import hourly as hourly_provider
from meteostat.providers.meteostat import observations

# The observations provider only covers the last few days
BASE = datetime.now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=6)


def _t(hours: int) -> datetime:
    return BASE + timedelta(hours=hours)


def _df(rows) -> pd.DataFrame:
    index = pd.MultiIndex.from_tuples(
        [(pd.Timestamp(time), source) for time, source, *_ in rows],
        names=["time", "source"],
    )
    return pd.DataFrame(
        {
            "temp": [row[2] for row in rows],
            "wspd": [row[3] for row in rows],
        },
        index=index,
    )


# Validated hourly data, ending before the observations
HOURLY = _df(
    [
        (_t(0), "metar", 4.0, 10.0),
        (_t(1), "metar", 5.0, None),
        (_t(2), "dwd_mosmix", 9.0, 9.0),
    ]
)

# Real-time observations, aggregated to hourly records
OBSERVATIONS = _df(
    [
        (_t(1), "metar", 5.5, 12.0),
        (_t(2), "metar", 6.0, 13.0),
        (_t(3), "metar", 7.0, 14.0),
    ]
)


@pytest.fixture
def mock_providers(mocker):
    hourly = mocker.patch.object(hourly_provider, "fetch", return_value=HOURLY)
    obs = mocker.patch.object(observations, "fetch", return_value=OBSERVATIONS)
    return hourly, obs


def test_default_providers(mock_providers, mock_stations_database):
    ts = ms.hourly("10637", _t(0), _t(3))
    df = ts.fetch(sources=True)

    assert df is not None
    assert len(df) == 4
    # Observations fill the hours after the regular data
    assert df.loc[_t(3), "temp"] == 7.0


def test_validated_data_takes_precedence(mock_providers, mock_stations_database):
    df = ms.hourly("10637", _t(0), _t(3)).fetch()

    assert df is not None
    # Same source and time: the hourly data wins ...
    assert df.loc[_t(1), "temp"] == 5.0
    # ... and missing values are taken from the observations
    assert df.loc[_t(1), "wspd"] == 12.0


def test_observations_take_precedence_over_model_data(
    mock_providers, mock_stations_database
):
    df = ms.hourly("10637", _t(0), _t(3)).fetch(sources=True)

    assert df is not None
    assert df.loc[_t(2), "temp"] == 6.0
    assert df.loc[_t(2), "temp_source"] == "metar"


def test_unsquashed_has_no_duplicates(mock_providers, mock_stations_database):
    df = ms.hourly("10637", _t(0), _t(3)).fetch(squash=False)

    assert df is not None
    assert not df.index.has_duplicates


def test_observations_only(mock_providers, mock_stations_database):
    hourly, _ = mock_providers
    df = ms.hourly("10637", _t(0), _t(3), providers=[ms.Provider.OBSERVATIONS]).fetch()

    hourly.assert_not_called()
    assert df is not None
    assert df["temp"].tolist() == [5.5, 6.0, 7.0]


def test_past_requests_skip_observations(mock_providers, mock_stations_database):
    _, obs = mock_providers
    ms.hourly("10637", datetime(2024, 1, 1), datetime(2024, 1, 2))

    obs.assert_not_called()


def test_combine_duplicates():
    index = pd.MultiIndex.from_tuples(
        [("a", 1), ("a", 1), ("b", 1)], names=["source", "time"]
    )
    df = pd.DataFrame({"x": [None, 2.0, 3.0], "y": [1.0, 5.0, None]}, index=index)

    result = DataService.combine_duplicates(df)

    assert result.loc[("a", 1)].tolist() == [2.0, 1.0]
    assert len(result) == 2
