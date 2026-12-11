"""
Test sub-hourly time series: ms.subhourly()

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta
from io import BytesIO
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import requests

import meteostat as ms
from meteostat.api.config import config
from meteostat.providers.meteostat import observations as file_provider
from meteostat.providers.noaa import metar_cycle

# The real-time providers only cover the last few days
BASE = datetime.now().replace(minute=0, second=0, microsecond=0) - timedelta(hours=6)
START = BASE - timedelta(hours=1)
END = BASE + timedelta(hours=2)


def _t(minutes: int) -> datetime:
    return BASE + timedelta(minutes=minutes)


ROWS = [
    # station, time, source, temp, rhum, prcp, wspd, coco
    ("10637", _t(-10), "metar", 4.0, 93, None, 13.0, None),
    ("10637", _t(0), "dwd_poi", 3.8, 95, 0.7, 15.0, 8),
    ("10637", _t(0), "metar", 3.9, 94, None, 14.0, None),
    ("10637", _t(20), "metar", 4.0, 93, None, 16.7, None),
    ("10637", _t(50), "metar", 4.5, None, None, 9.3, None),
    ("10637", _t(60), "dwd_poi", 4.1, 95, 0.0, None, 7),
    ("10635", _t(60), "metar", 1.0, 80, None, 5.0, None),
]

COLUMNS = ["station", "time", "source", "temp", "rhum", "prcp", "wspd", "coco"]


def _parquet_bytes(rows=ROWS) -> bytes:
    df = pd.DataFrame(rows, columns=pd.Index(COLUMNS))
    df["time"] = pd.to_datetime(df["time"])
    df["rhum"] = df["rhum"].astype("UInt8")
    df["coco"] = df["coco"].astype("UInt8")
    buffer = BytesIO()
    df.to_parquet(buffer, engine="pyarrow", index=False)
    return buffer.getvalue()


def _response(status: int, content: bytes = b"") -> MagicMock:
    response = MagicMock()
    response.status_code = status
    response.content = content
    if status >= 400:
        response.raise_for_status.side_effect = requests.HTTPError(str(status))
    return response


@pytest.fixture(autouse=True)
def disable_cache():
    original = config.cache_enable
    config.cache_enable = False
    file_provider.get_df.clear()
    yield
    file_provider.get_df.clear()
    config.cache_enable = original


@pytest.fixture
def mock_get():
    with patch.object(
        file_provider.network_service,
        "get",
        return_value=_response(200, _parquet_bytes()),
    ) as get:
        yield get


def test_exported():
    from meteostat.api.subhourly import subhourly

    assert ms.subhourly is subhourly


def test_subhourly(mock_get, mock_stations_database):
    """
    Times are those of the original reports
    """
    ts = ms.subhourly("10637", START, END)
    df = ts.fetch()

    mock_get.assert_called_once_with("https://data.meteostat.net/observations.parquet")
    assert ts.granularity is ms.Granularity.SUBHOURLY
    assert ts.freq is None
    assert df is not None
    assert list(df.index) == [_t(-10), _t(0), _t(20), _t(50), _t(60)]


def test_subhourly_squash(mock_get, mock_stations_database):
    """
    Reports of the same time are squashed by source priority
    """
    df = ms.subhourly("10637", START, END).fetch(sources=True)

    assert df is not None
    # DWD POI has a higher priority than METAR
    assert df.loc[_t(0), "temp"] == 3.8
    assert df.loc[_t(0), "temp_source"] == "dwd_poi"


def test_subhourly_unsquashed(mock_get, mock_stations_database):
    df = ms.subhourly("10637", START, END).fetch(squash=False)

    assert df is not None
    assert list(df.index.names) == ["time", "source"]
    assert len(df) == 6


def test_subhourly_time_range(mock_get, mock_stations_database):
    df = ms.subhourly("10637", BASE, _t(30)).fetch()

    assert df is not None
    assert list(df.index) == [_t(0), _t(20)]


def test_subhourly_no_fill(mock_get, mock_stations_database):
    """
    Sub-hourly data has no regular frequency, so no rows are added
    """
    df = ms.subhourly("10637", START, END).fetch(fill=True)

    assert df is not None
    assert len(df) == 5


def test_subhourly_completeness(mock_get, mock_stations_database):
    assert ms.subhourly("10637", START, END).completeness() is None


def test_subhourly_multiple_stations(mock_get, mock_stations_database):
    """
    The file is loaded once for all stations
    """
    df = ms.subhourly(["10637", "10635"], START, END).fetch()

    mock_get.assert_called_once()
    assert df is not None
    assert set(df.index.get_level_values("station")) == {"10637", "10635"}


def test_subhourly_station_without_reports(mock_get, mock_stations_database):
    assert ms.subhourly("10532", START, END).fetch() is None


def test_subhourly_http_error(mock_stations_database):
    with patch.object(
        file_provider.network_service, "get", return_value=_response(500)
    ):
        assert ms.subhourly("10637", START, END).fetch() is None


def test_subhourly_attribution(mock_get, mock_stations_database):
    ts = ms.subhourly("10637", START, END)

    assert sorted(ts.providers) == ["dwd_poi", "metar"]
    assert ts.attribution == "Meteostat, Deutscher Wetterdienst"


def test_subhourly_parameters(mock_get, mock_stations_database):
    df = ms.subhourly(
        "10637", START, END, parameters=[ms.Parameter.TEMP, ms.Parameter.COCO]
    ).fetch()

    assert df is not None
    assert list(df.columns) == ["temp", "coco"]


def test_subhourly_timezone(mock_get, mock_stations_database):
    df = ms.subhourly("10637", START, END, timezone="Europe/Berlin").fetch()

    assert df is not None
    assert isinstance(df.index, pd.DatetimeIndex)
    assert str(df.index.tz) == "Europe/Berlin"


def test_subhourly_hourly_provider(mock_get, mock_hourly_fetch, mock_stations_database):
    """
    Hourly providers can be used for sub-hourly data
    """
    df = ms.subhourly(
        "10637",
        datetime(2024, 1, 1, 15),
        datetime(2024, 1, 1, 17),
        providers=[ms.Provider.HOURLY],
    ).fetch()

    mock_hourly_fetch.assert_called_once()
    assert df is not None
    assert len(df) == 3


def test_subhourly_identical_reports(mock_get, mock_stations_database):
    """
    Reports returned by several providers are only included once
    """
    index = pd.MultiIndex.from_tuples(
        [
            (_t(20), "metar"),  # Identical to the report in the file
            (_t(80), "metar"),  # New
        ],
        names=["time", "source"],
    )
    cycle = pd.DataFrame(
        {
            "temp": [4.0, 4.4],
            "rhum": [93.0, 90.0],
            "prcp": [None, None],
            "wspd": [16.7, 10.0],
            "coco": [None, None],
        },
        index=index,
    )

    with patch.object(metar_cycle, "fetch", return_value=cycle):
        df = ms.subhourly(
            "10637",
            START,
            END,
            providers=[ms.Provider.OBSERVATIONS, ms.Provider.METAR_CYCLE],
        ).fetch(squash=False)

    assert df is not None
    assert not df.index.has_duplicates
    assert len(df) == 7


def test_subhourly_hourly_providers_rejected_elsewhere(
    mock_get, mock_stations_database
):
    """
    Sub-hourly providers can't be used for hourly data
    """
    assert (
        ms.hourly("10637", START, END, providers=[ms.Provider.OBSERVATIONS]).fetch()
        is None
    )
    mock_get.assert_not_called()


def test_subhourly_large_request_blocked(mock_stations_database):
    with pytest.raises(ValueError, match="Sub-hourly requests longer than 1 year"):
        ms.subhourly("10637", datetime(2020, 1, 1), datetime(2024, 1, 1))

    with pytest.raises(ValueError, match="without a start date"):
        ms.subhourly("10637", None, datetime(2024, 1, 1))
