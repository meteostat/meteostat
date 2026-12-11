"""
Test real-time observations: ms.observations(), the Observations class
and their use in the default hourly provider

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta, timezone
from io import BytesIO
from typing import Optional, cast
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
from meteostat.typing import ObservationsRequest, ProviderRequest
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
    file_provider.clear_memory()
    yield
    file_provider.clear_memory()
    config.cache_enable = original


def _patch_file(rows=ROWS):
    return patch.object(
        file_provider.network_service,
        "get",
        return_value=_response(200, _parquet_bytes(rows)),
    )


def _df(df: Optional[pd.DataFrame]) -> pd.DataFrame:
    """
    A DataFrame returned by fetch() which mustn't be None
    """
    assert df is not None
    return df


def _pick(df: Optional[pd.DataFrame], parameter: str, station=None):
    """
    The only value of a parameter in fetch(latest=True) output, along with
    its time and source
    """
    df = _df(df)
    if station is not None:
        df = df.xs(station, level="station")
    values = df[parameter].dropna()
    assert len(values) == 1
    time, source = values.index[0]
    return values.iloc[0], time, source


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
        df = _df(obs.fetch())

        mock_get.assert_called_once_with(
            "https://data.meteostat.net/observations.parquet"
        )
        assert isinstance(obs, ms.Observations)
        assert len(obs) == len(ROWS)
        assert list(df.index.names) == ["station", "time", "source"]
        assert list(df.columns) == ["temp", "rhum", "prcp", "wspd", "coco"]
        assert all(dtype == "float64" for dtype in df.dtypes)

    def test_single_station(self, mock_get):
        df = _df(ms.observations("10635").fetch())

        # Like time series, single-station queries have no station level
        assert list(df.index.names) == ["time", "source"]
        assert len(df) == 1

    def test_multiple_stations(self, mock_get):
        df = _df(ms.observations(["10635", "10637"]).fetch())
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
            assert df is not None

        assert df.loc[(pd.Timestamp("2026-12-09 19:20"), "metar"), "temp"] == 4.2
        assert df.loc[(pd.Timestamp("2026-12-09 19:50"), "metar"), "temp"] == 4.4
        assert len(df) == 7

    def test_str(self, mock_get):
        assert "10635" in str(ms.observations("10635"))
        assert str(ms.observations("XXXXX")) == "Empty observations"
        assert ms.observations("XXXXX").providers == []

    def test_clean(self):
        rows = [*ROWS, ("10635", "2026-12-09 19:20", "metar", 1.5, 150, None, 5, None)]
        with _patch_file(rows):
            obs = ms.observations("10635")

        assert _df(obs.fetch(clean=False))["rhum"].max() == 150
        assert _df(obs.fetch())["rhum"].max() == 80

        # Invalid values never win "latest"
        assert _pick(obs.fetch(latest=True), "rhum")[0] == 80

    def test_latest_without_valid_values(self):
        rows = [("10635", "2026-12-09 19:20", "metar", None, 150, None, None, None)]
        with _patch_file(rows):
            obs = ms.observations("10635")

        assert obs.fetch(latest=True, clean=False) is not None
        assert obs.fetch(latest=True) is None

    def test_units(self, mock_get):
        df = _df(
            ms.observations("10637").fetch(latest=True, units=ms.UnitSystem.IMPERIAL)
        )
        value, time, _ = _pick(df, "temp")
        assert value == pytest.approx(39.6)
        assert time == datetime(2026, 12, 9, 19, 20)

    def test_humanize(self, mock_get):
        df = _df(ms.observations("10637").fetch(latest=True, humanize=True))
        assert isinstance(df["coco"].dropna().iloc[0], str)

    def test_timezone(self, mock_get):
        obs = ms.observations("10637", timezone="Europe/Berlin")
        assert obs.timezone == "Europe/Berlin"

        df = _df(obs.fetch())
        assert str(df.index.get_level_values("time").tz) == "Europe/Berlin"
        assert df.index.get_level_values("time").max() == pd.Timestamp(
            "2026-12-09 20:20", tz="Europe/Berlin"
        )

    def test_timezone_latest(self, mock_get):
        df = ms.observations(["10635", "10637"], timezone="America/New_York").fetch(
            latest=True
        )

        assert str(df.index.get_level_values("time").tz) == "America/New_York"
        value, time, _ = _pick(df, "temp", "10637")
        assert time == pd.Timestamp("2026-12-09 14:20", tz="America/New_York")
        # Selection is unaffected by the time zone
        assert value == 4.2

    def test_without_timezone_times_are_naive_utc(self, mock_get):
        df = _df(ms.observations("10637").fetch(latest=True))
        assert df.index.get_level_values("time").tz is None

    def test_unknown_timezone_raises(self, mock_get):
        with pytest.raises(Exception, match="Mars/Base"):
            ms.observations("10637", timezone="Mars/Base")
        mock_get.assert_not_called()

    def test_utcnow(self):
        now = observations_module._utcnow()
        assert now.tzinfo is None
        assert abs(datetime.now(timezone.utc).replace(tzinfo=None) - now) < timedelta(
            seconds=5
        )

    def test_max_age(self, mock_get):
        now = datetime(2026, 12, 9, 19, 30)
        with patch.object(observations_module, "_utcnow", return_value=now):
            df = _df(ms.observations("10637", max_age=timedelta(minutes=45)).fetch())
            seconds = _df(ms.observations("10637", max_age=45 * 60).fetch())

        times = df.index.get_level_values("time")
        assert times.min() == pd.Timestamp("2026-12-09 18:50")
        assert len(df) == 3
        pd.testing.assert_frame_equal(df, seconds)

    def test_max_age_latest(self, mock_get):
        """Parameters without a value within max_age are left out"""
        now = datetime(2026, 12, 9, 19, 30)
        with patch.object(observations_module, "_utcnow", return_value=now):
            df = _df(ms.observations(max_age=timedelta(minutes=20)).fetch(latest=True))

        assert df.index.get_level_values("station").unique().tolist() == ["10637"]
        assert _pick(df, "temp", "10637")[0] == 4.2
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

    def test_parameters(self, mock_get):
        df = ms.observations(
            "10637", parameters=[ms.Parameter.WSPD, ms.Parameter.TEMP]
        ).fetch()
        assert df is not None

        # Same column order as time series
        assert list(df.columns) == ["temp", "wspd"]
        assert len(df) == 6

    def test_parameters_drop_reports_without_values(self, mock_get):
        obs = ms.observations(parameters=[ms.Parameter.PRCP])
        df = _df(obs.fetch())

        assert list(df.columns) == ["prcp"]
        assert df.index.get_level_values("source").unique().tolist() == ["dwd_poi"]
        assert obs.providers == ["dwd_poi"]
        assert obs.attribution == "Meteostat, Deutscher Wetterdienst"

    def test_parameters_without_data_are_filled(self, mock_get):
        df = ms.observations(
            "10637", parameters=[ms.Parameter.TEMP, ms.Parameter.PRES]
        ).fetch()
        assert df is not None

        assert list(df.columns) == ["temp", "pres"]
        assert df["pres"].isna().all()
        assert df["pres"].dtype == "float64"

    def test_parameters_only_without_data(self, mock_get):
        obs = ms.observations("10637", parameters=[ms.Parameter.PRES])
        assert obs.empty
        assert obs.fetch() is None

    def test_parameters_unsupported_are_ignored(self, mock_get):
        df = _df(
            ms.observations(
                "10637", parameters=[ms.Parameter.TEMP, cast(ms.Parameter, "foo")]
            ).fetch()
        )
        assert list(df.columns) == ["temp"]

    def test_parameters_empty(self, mock_get):
        assert ms.observations("10637", parameters=[]).empty

    def test_parameters_latest(self, mock_get):
        df = _df(
            ms.observations("10637", parameters=[ms.Parameter.COCO]).fetch(latest=True)
        )

        assert list(df.columns) == ["coco"]
        assert len(df) == 1
        assert _pick(df, "coco")[0] == 7

    def test_location(self, mock_get):
        meta = pd.DataFrame(
            {"latitude": [50.05], "longitude": [8.6], "elevation": [111]},
            index=pd.Index(["10637"], name="id"),
        )
        with patch.object(
            observations_module, "stations", return_value=meta
        ) as stations:
            df = _df(ms.observations(["10637"]).fetch(latest=True, location=True))

        stations.assert_called_once_with()
        assert (df["latitude"] == 50.05).all()


class TestToHourly:
    """Test aggregation of raw observations to hourly records"""

    def test_empty(self):
        assert observations_to_hourly(pd.DataFrame()).empty

    def test_assigns_next_full_hour(self, mock_get):
        df = observations_to_hourly(_df(ms.observations(["10637"]).fetch()))
        metar = df.xs("metar", level="source").droplevel("station")

        # 17:50 -> 18:00, 18:20 + 18:50 -> 19:00, 19:20 -> 20:00
        assert metar.index.tolist() == [
            datetime(2026, 12, 9, 18),
            datetime(2026, 12, 9, 19),
            datetime(2026, 12, 9, 20),
        ]

    def test_latest_non_missing_value_per_column(self, mock_get):
        df = observations_to_hourly(_df(ms.observations(["10637"]).fetch()))
        row = df.loc[("10637", datetime(2026, 12, 9, 19), "metar")]

        assert row["temp"] == 4.5  # 18:50
        assert row["wspd"] == 9.3  # 18:50
        assert row["rhum"] == 93  # 18:20, as 18:50 is missing

    def test_sources_are_kept_apart(self, mock_get):
        df = observations_to_hourly(_df(ms.observations(["10637"]).fetch()))
        row = df.loc[("10637", datetime(2026, 12, 9, 19), "dwd_poi")]
        assert row["temp"] == 4.1


class TestLatest:
    """Test ms.observations(latest=True)"""

    def test_layout(self, mock_get):
        df = _df(ms.observations().fetch(latest=True))

        assert df.index.names == ["station", "time", "source"]
        assert df.columns.tolist() == ["temp", "rhum", "prcp", "wspd", "coco"]
        assert (df.dtypes == "float64").all()
        # Only rows holding a latest value; each value appears once
        assert df.index.tolist() == [
            ("10635", datetime(2026, 12, 9, 19), "metar"),
            ("10637", datetime(2026, 12, 9, 19), "dwd_poi"),
            ("10637", datetime(2026, 12, 9, 19, 20), "metar"),
        ]
        assert (df.xs("10637", level="station").notna().sum() == 1).all()

    def test_single_station_drops_station_level(self, mock_get):
        df = _df(ms.observations("10637").fetch(latest=True))
        assert df.index.names == ["time", "source"]

    def test_one_row_per_station(self, mock_get):
        flat = (
            _df(ms.observations().fetch(latest=True)).groupby(level="station").first()
        )
        assert flat.index.tolist() == ["10635", "10637"]
        assert flat.loc["10637", "temp"] == 4.2
        assert flat.loc["10637", "coco"] == 7

    def test_latest_hour_wins_over_priority(self, mock_get):
        df = _df(ms.observations("10637").fetch(latest=True))

        # The METAR from 19:20 belongs to the 20:00 hour, which is more recent
        # than the higher-priority DWD POI observation from 19:00
        assert _pick(df, "temp") == (4.2, datetime(2026, 12, 9, 19, 20), "metar")

    def test_missing_values_are_skipped(self, mock_get):
        df = _df(ms.observations("10637").fetch(latest=True))

        # Only reported by DWD POI
        assert _pick(df, "coco") == (7, datetime(2026, 12, 9, 19), "dwd_poi")

        # DWD POI at 19:00 has no value, METAR 19:20 is in a later hour
        assert _pick(df, "wspd")[0] == 11.1

    def test_priority_wins_within_same_hour(self):
        rows = [
            ("10637", "2026-12-09 18:50", "metar", 4.5, 90, None, 10.0, None),
            ("10637", "2026-12-09 19:00", "dwd_poi", 4.1, 95, None, None, None),
        ]
        df = pd.DataFrame(rows, columns=pd.Index(COLUMNS))
        df["time"] = pd.to_datetime(df["time"])
        buffer = BytesIO()
        df.to_parquet(buffer, engine="pyarrow", index=False)

        with patch.object(
            file_provider.network_service,
            "get",
            return_value=_response(200, buffer.getvalue()),
        ):
            df = _df(ms.observations("10637").fetch(latest=True))

        # Both belong to the 19:00 hour; DWD POI has a higher priority than
        # METAR even though the METAR value is the most recent reading
        value, _, source = _pick(df, "temp")
        assert (value, source) == (4.1, "dwd_poi")

        # Missing in DWD POI, so METAR is used
        assert _pick(df, "wspd")[2] == "metar"

        # Parameters without any value are omitted
        assert "prcp" not in df.columns

    def test_multiple_stations(self, mock_get):
        df = _df(ms.observations(["10635", "10637"]).fetch(latest=True))
        assert _pick(df, "temp", "10635")[0] == 1.0
        assert _pick(df, "temp", "10637")[0] == 4.2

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

    def test_observations_error_returns_none(self):
        with patch.object(
            hourly_provider.observations, "fetch", side_effect=RuntimeError("boom")
        ):
            assert hourly_provider.get_recent("10637", None) is None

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
            patch.object(hourly_provider.observations, "fetch") as observations,
        ):
            hourly_provider.fetch(req)

        observations.assert_not_called()

    def test_fetch_skips_observations_if_regular_data_covers_request(self):
        df = _csv_df([("2026-12-09 23:00", "dwd_hourly", 1.0)])
        req = ProviderRequest(
            station=ms.Station(id="10637"),
            parameters=[ms.Parameter.TEMP],
            start=datetime(2026, 12, 9),
            end=datetime(2026, 12, 9, 23),
        )

        with (
            patch.object(hourly_provider, "get_df", return_value=df),
            patch.object(hourly_provider, "datetime", wraps=datetime) as dt,
            patch.object(hourly_provider.observations, "fetch") as observations,
        ):
            dt.now.return_value = datetime(2026, 12, 10, 12)
            hourly_provider.fetch(req)

        observations.assert_not_called()

    def test_fetch_skips_observations_if_disabled(self):
        req = ProviderRequest(
            station=ms.Station(id="10637"),
            parameters=[ms.Parameter.TEMP],
            start=datetime(2026, 12, 9),
            end=datetime(2026, 12, 9, 23),
        )

        with (
            config.override(hourly_observations=False),
            patch.object(hourly_provider, "get_df", return_value=None),
            patch.object(hourly_provider, "datetime", wraps=datetime) as dt,
            patch.object(hourly_provider.observations, "fetch") as observations,
        ):
            dt.now.return_value = datetime(2026, 12, 9, 21)
            hourly_provider.fetch(req)

        observations.assert_not_called()


class TestNeedsRecent:
    """Test when the hourly provider asks for real-time observations"""

    NOW = datetime(2026, 12, 10, 12)

    def _needs(self, end: datetime, df: Optional[pd.DataFrame]) -> bool:
        with patch.object(hourly_provider, "datetime", wraps=datetime) as dt:
            dt.now.return_value = self.NOW
            return hourly_provider.needs_recent(end, df)

    def test_outside_window(self):
        assert not self._needs(datetime(2026, 12, 6), None)

    def test_without_regular_data(self):
        assert self._needs(datetime(2026, 12, 10, 23), None)

    def test_ends_after_regular_data(self):
        df = _csv_df([("2026-12-10 08:00", "dwd_hourly", 1.0)])
        assert self._needs(datetime(2026, 12, 10, 23), df)

    def test_covered_by_regular_data(self):
        df = _csv_df([("2026-12-10 08:00", "dwd_hourly", 1.0)])
        assert not self._needs(datetime(2026, 12, 10, 8), df)

    def test_model_data_does_not_count(self):
        df = _csv_df(
            [
                ("2026-12-10 08:00", "dwd_hourly", 1.0),
                ("2026-12-10 23:00", "dwd_mosmix", 2.0),
            ]
        )
        assert self._needs(datetime(2026, 12, 10, 23), df)


class TestObservationsMemory:
    """Test the in-memory copy of the observations file"""

    def test_downloads_once_for_many_stations(self, mock_get):
        for station in ["10637", "10635", "10637"]:
            hourly_provider.get_recent(station, None)

        assert mock_get.call_count == 1

    def test_reloads_after_ttl(self, mock_get):
        with patch.object(file_provider.time, "monotonic", return_value=1000.0):
            file_provider.get_df(config.observations_endpoint, reuse=True)
        with patch.object(
            file_provider.time,
            "monotonic",
            return_value=1000.0 + config.observations_ttl,
        ):
            file_provider.get_df(config.observations_endpoint, reuse=True)

        assert mock_get.call_count == 2

    def test_fetch_all_stations_returns_copy(self, mock_get):
        req = ObservationsRequest()
        df = _df(file_provider.fetch(req, reuse=True))
        df["temp"] = 0.0

        shared = file_provider.get_df(config.observations_endpoint, reuse=True)
        assert (shared["temp"] != 0.0).any()

    def test_observations_respect_disabled_cache(self, mock_get):
        # The disable_cache fixture turns the cache off
        ms.observations().fetch()
        ms.observations().fetch()

        assert mock_get.call_count == 2

    def test_observations_reuse_copy_with_cache(self, mock_get, tmp_path):
        with config.override(cache_enable=True, cache_directory=str(tmp_path)):
            ms.observations().fetch()
            ms.observations().fetch()

        assert mock_get.call_count == 1
