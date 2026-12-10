"""
Test real-time observations: ms.observations(), the Observations class
and their use in the default hourly provider

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta
from io import BytesIO
from unittest.mock import MagicMock, patch

import pandas as pd
import pytest
import requests

import meteostat as ms
from meteostat.api import observations as observations_module
from meteostat.api.config import config
from meteostat.providers.meteostat import hourly as hourly_provider
from meteostat.providers.meteostat import observations as file_provider
from meteostat.providers.noaa import metar_cycle
from meteostat.typing import ProviderRequest
from meteostat.utils.data import observations_to_hourly

ROWS = [
    # station, time, source, temp, rhum, prcp, wspd, coco
    ("10637", "2026-12-09 17:50", "metar", 4.0, 93, None, 13.0, None),
    ("10637", "2026-12-09 18:00", "dwd_poi", 3.8, 95, 0.7, 15.0, 8),
    ("10637", "2026-12-09 18:20", "metar", 4.0, 93, None, 16.7, None),
    ("10637", "2026-12-09 18:50", "metar", 4.5, None, None, 9.3, None),
    ("10637", "2026-12-09 19:00", "dwd_poi", 4.1, 95, 0.0, None, 7),
    ("10637", "2026-12-09 19:20", "metar", 4.2, 92, None, 11.1, None),
    ("10635", "2026-12-09 19:00", "metar", 1.0, 80, None, 5.0, None),
]

COLUMNS = ["station", "time", "source", "temp", "rhum", "prcp", "wspd", "coco"]


def _parquet_bytes(rows=ROWS) -> bytes:
    df = pd.DataFrame(rows, columns=COLUMNS)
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
    yield
    config.cache_enable = original


def _patch_file(rows=ROWS):
    return patch.object(
        file_provider.network_service,
        "get",
        return_value=_response(200, _parquet_bytes(rows)),
    )


@pytest.fixture
def mock_get():
    with _patch_file() as get:
        yield get


class TestObservations:
    """Test ms.observations()"""

    def test_exported(self):
        assert ms.observations is observations_module.observations
        assert ms.Observations is observations_module.Observations

    def test_all_stations(self, mock_get):
        obs = ms.observations()
        df = obs.fetch()

        mock_get.assert_called_once_with(
            "https://data.meteostat.net/observations.parquet"
        )
        assert isinstance(obs, ms.Observations)
        assert len(obs) == len(ROWS)
        assert list(df.index.names) == ["station", "time", "source"]
        assert list(df.columns) == ["temp", "rhum", "prcp", "wspd", "coco"]
        assert all(dtype == "float64" for dtype in df.dtypes)

    def test_single_station(self, mock_get):
        df = ms.observations("10635").fetch()

        # Like time series, single-station queries have no station level
        assert list(df.index.names) == ["time", "source"]
        assert len(df) == 1

    def test_multiple_stations(self, mock_get):
        df = ms.observations(["10635", "10637"]).fetch()
        assert len(df) == len(ROWS)
        assert "station" in df.index.names

    def test_unknown_station(self, mock_get):
        obs = ms.observations("XXXXX")
        assert obs.empty
        assert obs.fetch() is None

    def test_http_error_returns_empty(self):
        with patch.object(
            file_provider.network_service, "get", return_value=_response(500)
        ):
            assert ms.observations().empty

    def test_attribution(self, mock_get):
        obs = ms.observations()
        assert sorted(obs.providers) == ["dwd_poi", "metar"]
        assert obs.attribution == "Meteostat, Deutscher Wetterdienst"
        assert obs.commercial

    def test_invalid_provider_is_skipped(self, mock_get):
        obs = ms.observations(providers=[ms.Provider.HOURLY])
        assert obs.empty
        mock_get.assert_not_called()

    def test_first_provider_wins_for_identical_reports(self, mock_get):
        index = pd.MultiIndex.from_tuples(
            [
                ("10637", pd.Timestamp("2026-12-09 19:20"), "metar"),  # Duplicate
                ("10637", pd.Timestamp("2026-12-09 19:50"), "metar"),  # New
            ],
            names=["station", "time", "source"],
        )
        cycle = pd.DataFrame({"temp": [9.9, 4.4]}, index=index)

        with patch.object(metar_cycle, "fetch", return_value=cycle):
            df = ms.observations(
                "10637",
                providers=[ms.Provider.OBSERVATIONS, ms.Provider.METAR_CYCLE],
            ).fetch()

        assert df.loc[(pd.Timestamp("2026-12-09 19:20"), "metar"), "temp"] == 4.2
        assert df.loc[(pd.Timestamp("2026-12-09 19:50"), "metar"), "temp"] == 4.4
        assert len(df) == 7

    def test_clean(self):
        rows = [*ROWS, ("10635", "2026-12-09 19:20", "metar", 1.5, 150, None, 5, None)]
        with _patch_file(rows):
            obs = ms.observations("10635")

        assert obs.fetch(clean=False)["rhum"].max() == 150
        assert obs.fetch()["rhum"].max() == 80

        # Invalid values never win "latest"
        assert obs.fetch(latest=True).loc["10635", "rhum"] == 80

    def test_units(self, mock_get):
        df = ms.observations("10637").fetch(latest=True, units=ms.UnitSystem.IMPERIAL)
        assert df.loc["10637", "temp"] == pytest.approx(39.6)
        assert df.loc["10637", "temp_time"] == datetime(2026, 12, 9, 19, 20)

    def test_humanize(self, mock_get):
        df = ms.observations("10637").fetch(latest=True, humanize=True)
        assert isinstance(df.loc["10637", "coco"], str)

    def test_timezone(self, mock_get):
        obs = ms.observations("10637", timezone="Europe/Berlin")
        assert obs.timezone == "Europe/Berlin"

        df = obs.fetch()
        assert str(df.index.get_level_values("time").tz) == "Europe/Berlin"
        assert df.index.get_level_values("time").max() == pd.Timestamp(
            "2026-12-09 20:20", tz="Europe/Berlin"
        )

    def test_timezone_latest(self, mock_get):
        df = ms.observations(["10635", "10637"], timezone="America/New_York").fetch(
            latest=True
        )

        assert str(df["temp_time"].dt.tz) == "America/New_York"
        assert df.loc["10637", "temp_time"] == pd.Timestamp(
            "2026-12-09 14:20", tz="America/New_York"
        )
        # Selection is unaffected by the time zone
        assert df.loc["10637", "temp"] == 4.2

    def test_without_timezone_times_are_naive_utc(self, mock_get):
        df = ms.observations("10637").fetch(latest=True)
        assert df["temp_time"].dt.tz is None

    def test_unknown_timezone_raises(self, mock_get):
        with pytest.raises(Exception, match="Mars/Base"):
            ms.observations("10637", timezone="Mars/Base")
        mock_get.assert_not_called()

    def test_max_age(self, mock_get):
        now = datetime(2026, 12, 9, 19, 30)
        with patch.object(observations_module, "_utcnow", return_value=now):
            df = ms.observations("10637", max_age=timedelta(minutes=45)).fetch()
            seconds = ms.observations("10637", max_age=45 * 60).fetch()

        times = df.index.get_level_values("time")
        assert times.min() == pd.Timestamp("2026-12-09 18:50")
        assert len(df) == 3
        pd.testing.assert_frame_equal(df, seconds)

    def test_max_age_latest(self, mock_get):
        """Parameters without a value within max_age are left out"""
        now = datetime(2026, 12, 9, 19, 30)
        with patch.object(observations_module, "_utcnow", return_value=now):
            df = ms.observations(max_age=timedelta(minutes=20)).fetch(latest=True)

        assert list(df.index) == ["10637"]
        assert df.loc["10637", "temp"] == 4.2
        assert "wspd" in df.columns and "prcp" not in df.columns

    def test_max_age_without_recent_data(self, mock_get):
        now = datetime(2026, 12, 10, 12, 0)
        with patch.object(observations_module, "_utcnow", return_value=now):
            obs = ms.observations("10637", max_age=3600)

        assert obs.empty
        assert obs.fetch() is None

    def test_max_age_must_be_positive(self, mock_get):
        with pytest.raises(ValueError, match="max_age"):
            ms.observations("10637", max_age=0)
        mock_get.assert_not_called()

    def test_location(self, mock_get):
        meta = pd.DataFrame(
            {"latitude": [50.05], "longitude": [8.6], "elevation": [111]},
            index=pd.Index(["10637"], name="id"),
        )
        with patch.object(
            observations_module, "stations", return_value=meta
        ) as stations:
            df = ms.observations("10637").fetch(latest=True, location=True)

        stations.assert_called_once_with(columns=["latitude", "longitude", "elevation"])
        assert df.loc["10637", "latitude"] == 50.05


class TestToHourly:
    """Test aggregation of raw observations to hourly records"""

    def test_assigns_next_full_hour(self, mock_get):
        df = observations_to_hourly(ms.observations(["10637"]).fetch())
        metar = df.xs("metar", level="source").droplevel("station")

        # 17:50 -> 18:00, 18:20 + 18:50 -> 19:00, 19:20 -> 20:00
        assert metar.index.tolist() == [
            datetime(2026, 12, 9, 18),
            datetime(2026, 12, 9, 19),
            datetime(2026, 12, 9, 20),
        ]

    def test_latest_non_missing_value_per_column(self, mock_get):
        df = observations_to_hourly(ms.observations(["10637"]).fetch())
        row = df.loc[("10637", datetime(2026, 12, 9, 19), "metar")]

        assert row["temp"] == 4.5  # 18:50
        assert row["wspd"] == 9.3  # 18:50
        assert row["rhum"] == 93  # 18:20, as 18:50 is missing

    def test_sources_are_kept_apart(self, mock_get):
        df = observations_to_hourly(ms.observations(["10637"]).fetch())
        row = df.loc[("10637", datetime(2026, 12, 9, 19), "dwd_poi")]
        assert row["temp"] == 4.1


class TestLatest:
    """Test ms.observations(latest=True)"""

    def test_layout(self, mock_get):
        df = ms.observations().fetch(latest=True, sources=True)

        assert df.index.name == "station"
        assert df.index.tolist() == ["10635", "10637"]
        assert df.columns.tolist() == [
            f"{parameter}{suffix}"
            for parameter in ("temp", "rhum", "prcp", "wspd", "coco")
            for suffix in ("", "_time", "_source")
        ]
        assert df["temp"].dtype == "float64"
        assert df["temp_time"].dtype == "datetime64[ns]"

    def test_without_sources(self, mock_get):
        df = ms.observations().fetch(latest=True)
        assert "temp_time" in df.columns
        assert not any(column.endswith("_source") for column in df.columns)

    def test_latest_hour_wins_over_priority(self, mock_get):
        row = ms.observations("10637").fetch(latest=True, sources=True).loc["10637"]

        # The METAR from 19:20 belongs to the 20:00 hour, which is more recent
        # than the higher-priority DWD POI observation from 19:00
        assert row["temp"] == 4.2
        assert row["temp_time"] == datetime(2026, 12, 9, 19, 20)
        assert row["temp_source"] == "metar"

    def test_missing_values_are_skipped(self, mock_get):
        row = ms.observations("10637").fetch(latest=True, sources=True).loc["10637"]

        # Only reported by DWD POI
        assert row["coco"] == 7
        assert row["coco_time"] == datetime(2026, 12, 9, 19)
        assert row["coco_source"] == "dwd_poi"

        # DWD POI at 19:00 has no value, METAR 19:20 is in a later hour
        assert row["wspd"] == 11.1

    def test_priority_wins_within_same_hour(self):
        rows = [
            ("10637", "2026-12-09 18:50", "metar", 4.5, 90, None, 10.0, None),
            ("10637", "2026-12-09 19:00", "dwd_poi", 4.1, 95, None, None, None),
        ]
        df = pd.DataFrame(rows, columns=COLUMNS)
        df["time"] = pd.to_datetime(df["time"])
        buffer = BytesIO()
        df.to_parquet(buffer, engine="pyarrow", index=False)

        with patch.object(
            file_provider.network_service,
            "get",
            return_value=_response(200, buffer.getvalue()),
        ):
            row = ms.observations("10637").fetch(latest=True, sources=True).loc["10637"]

        # Both belong to the 19:00 hour; DWD POI has a higher priority than
        # METAR even though the METAR value is the most recent reading
        assert row["temp_source"] == "dwd_poi"
        assert row["temp"] == 4.1

        # Missing in DWD POI, so METAR is used
        assert row["wspd_source"] == "metar"

        # Parameters without any value are omitted
        assert "prcp" not in row.index

    def test_multiple_stations(self, mock_get):
        df = ms.observations(["10635", "10637"]).fetch(latest=True)
        assert df.loc["10635", "temp"] == 1.0
        assert df.loc["10637", "temp"] == 4.2

    def test_single_station_keeps_station_index(self, mock_get):
        df = ms.observations("10637").fetch(latest=True)
        assert df.index.tolist() == ["10637"]

    def test_unknown_station_returns_none(self, mock_get):
        assert ms.observations("XXXXX").fetch(latest=True) is None


def _csv_df(rows) -> pd.DataFrame:
    """
    Regular hourly data as returned by the hourly provider's get_df()
    """
    index = pd.MultiIndex.from_tuples(
        [(pd.Timestamp(time), source) for time, source, _ in rows],
        names=["time", "source"],
    )
    return pd.DataFrame({"temp": [temp for *_, temp in rows]}, index=index)


class TestHourlyProvider:
    """Test the use of real-time observations in the default hourly provider"""

    def test_fills_hours_without_observations(self, mock_get):
        df = _csv_df(
            [
                ("2026-12-09 18:00", "dwd_poi", 3.9),  # Validated observation
                ("2026-12-09 19:00", "dwd_mosmix", 5.0),  # Model data only
            ]
        )

        recent = hourly_provider.get_recent("10637", df)
        times = recent.index.get_level_values("time")

        # 18:00 is covered by validated data, 19:00 and 20:00 are not
        assert datetime(2026, 12, 9, 18) not in times
        assert datetime(2026, 12, 9, 19) in times
        assert datetime(2026, 12, 9, 20) in times
        assert list(recent.index.names) == ["time", "source"]

    def test_without_regular_data(self, mock_get):
        recent = hourly_provider.get_recent("10637", None)
        assert len(recent.index.get_level_values("time").unique()) == 3

    def test_unknown_station(self, mock_get):
        assert hourly_provider.get_recent("XXXXX", None) is None

    def test_network_error_returns_none(self):
        with patch.object(
            file_provider.network_service,
            "get",
            side_effect=requests.ConnectionError(),
        ):
            assert hourly_provider.get_recent("10637", None) is None

    def test_fetch_merges_recent_observations(self, mock_get):
        df = _csv_df([("2026-12-09 18:00", "dwd_poi", 3.9)])
        req = ProviderRequest(
            station=ms.Station(id="10637"),
            parameters=[ms.Parameter.TEMP],
            start=datetime(2026, 12, 9),
            end=datetime(2026, 12, 9, 23),
        )

        with (
            patch.object(hourly_provider, "get_df", return_value=df),
            patch.object(hourly_provider, "datetime", wraps=datetime) as dt,
        ):
            dt.now.return_value = datetime(2026, 12, 9, 21)
            result = hourly_provider.fetch(req)

        assert result.loc[(pd.Timestamp("2026-12-09 18:00"), "dwd_poi"), "temp"] == 3.9
        assert result.loc[(pd.Timestamp("2026-12-09 20:00"), "metar"), "temp"] == 4.2

    def test_fetch_skips_observations_for_past_requests(self):
        df = _csv_df([("2020-01-01 00:00", "dwd_hourly", 1.0)])
        req = ProviderRequest(
            station=ms.Station(id="10637"),
            parameters=[ms.Parameter.TEMP],
            start=datetime(2020, 1, 1),
            end=datetime(2020, 1, 31),
        )

        with (
            patch.object(hourly_provider, "get_df", return_value=df),
            patch.object(hourly_provider, "observations") as observations,
        ):
            hourly_provider.fetch(req)

        observations.assert_not_called()
