from datetime import datetime

import pandas as pd
import pytest

import meteostat as ms


def test_interpolate_preserves_all_nan_parameter_column(
    mocker,
    mock_stations_database,
    df_hourly,
    df_hourly_second_station,
    df_hourly_third_station,
):
    """
    A parameter that is entirely NaN across every interpolated station must
    still appear in the result as an all-null column, not disappear.

    reshape_by_source() melts the data and drops every row with a NaN value
    before pivoting back into columns, so a 100%-empty parameter ends up
    with zero rows and never reappears as a pivoted column. Regression test
    for that: fetch() returning a parameter (here "snwd") is not enough --
    it must survive interpolate() too.
    """
    # None of the three mocked stations report any snow depth for this
    # period; simulate that by nulling out the column in every fixture.
    no_snwd = [df_hourly, df_hourly_second_station, df_hourly_third_station]
    for df in no_snwd:
        df["snwd"] = None

    def side_effect(req):
        if req.station.id == "10635":
            return df_hourly_second_station
        elif req.station.id == "10532":
            return df_hourly_third_station
        return df_hourly

    mocker.patch("meteostat.providers.meteostat.hourly.fetch", side_effect=side_effect)

    start = datetime(2024, 1, 10, 0, 0)
    end = datetime(2024, 1, 10, 2, 0)
    station_10637 = ms.station("10637")
    station_10635 = ms.station("10635")
    station_10532 = ms.station("10532")
    assert station_10637 is not None
    assert station_10635 is not None
    assert station_10532 is not None

    ts = ms.hourly([station_10637, station_10635, station_10532], start, end)
    df = ts.fetch()
    assert df is not None
    assert "snwd" in df.columns
    assert df["snwd"].isna().all()

    point = ms.Point(50.3167, 8.5, 320)
    df_interpolated = ms.interpolate(ts, point).fetch()

    assert df_interpolated is not None
    assert "snwd" in df_interpolated.columns
    assert df_interpolated["snwd"].isna().all()
    # Other parameters must be unaffected
    assert df_interpolated["temp"].notna().any()


def test_interpolate_fetches_unfilled_hourly_series(
    mocker, mock_stations_database, mock_hourly_fetch
):
    """
    It must not fill missing hourly rows before spatial interpolation.
    """
    start = datetime(2024, 1, 10, 0, 0)
    end = datetime(2024, 1, 10, 2, 0)
    station_10637 = ms.station("10637")
    station_10635 = ms.station("10635")
    assert station_10637 is not None
    assert station_10635 is not None

    ts = ms.hourly([station_10637, station_10635], start, end)
    fetch_spy = mocker.patch.object(ts, "fetch", wraps=ts.fetch)

    ms.interpolate(ts, ms.Point(50.3167, 8.5, 320))

    fetch_spy.assert_called_once_with(fill=False, location=True, sources=True)


def test_interpolate(mock_stations_database, mock_hourly_fetch):
    """
    It interpolates data for a given point correctly
    """
    start = datetime(2024, 1, 10, 0, 0)
    end = datetime(2024, 1, 11, 23, 59)
    station_10637 = ms.station("10637")
    station_10635 = ms.station("10635")
    station_10532 = ms.station("10532")
    assert station_10637 is not None
    assert station_10635 is not None
    assert station_10532 is not None
    ts = ms.hourly(
        [
            station_10637,
            station_10635,
            station_10532,
        ],
        start,
        end,
    )
    df = ts.fetch()
    point = ms.Point(50.3167, 8.5, 320)
    test_interpolated = ms.interpolate(ts, point)
    df_interpolated = test_interpolated.fetch(sources=True)
    assert df_interpolated is not None
    assert len(df_interpolated) == 48
    assert (
        df_interpolated.iloc[0]["temp"]
        < df.xs("10637", level="station").iloc[0]["temp"]
    )
    assert (
        df_interpolated.iloc[0]["temp"]
        > df.xs("10635", level="station").iloc[0]["temp"]
    )
    # assert df_interpolated["temp"].mean() < df.xs("10637", level="station")["temp"].mean()
    # assert df_interpolated["temp"].mean() > df.xs("10635", level="station")["temp"].mean()


def test_interpolate_without_elevation(mock_stations_database, mock_hourly_fetch):
    """
    It interpolates data for a point without elevation
    """
    start = datetime(2024, 1, 10, 0, 0)
    end = datetime(2024, 1, 11, 23, 59)
    station_10637 = ms.station("10637")
    station_10635 = ms.station("10635")
    station_10532 = ms.station("10532")
    assert station_10637 is not None
    assert station_10635 is not None
    assert station_10532 is not None
    ts = ms.hourly(
        [
            station_10637,
            station_10635,
            station_10532,
        ],
        start,
        end,
    )
    # Create point without elevation (None)
    point = ms.Point(50.3167, 8.5)
    test_interpolated = ms.interpolate(ts, point)
    df_interpolated = test_interpolated.fetch(sources=True)
    assert df_interpolated is not None
    assert len(df_interpolated) == 48


def test_interpolate_rounding(mock_stations_database, mock_hourly_fetch):
    """
    It rounds interpolated values to appropriate precision
    """
    start = datetime(2024, 1, 10, 0, 0)
    end = datetime(2024, 1, 11, 23, 59)
    station_10637 = ms.station("10637")
    station_10635 = ms.station("10635")
    station_10532 = ms.station("10532")
    assert station_10637 is not None
    assert station_10635 is not None
    assert station_10532 is not None
    ts = ms.hourly(
        [
            station_10637,
            station_10635,
            station_10532,
        ],
        start,
        end,
    )
    point = ms.Point(50.3167, 8.5, 320)
    test_interpolated = ms.interpolate(ts, point)
    df_interpolated = test_interpolated.fetch(sources=True)

    assert df_interpolated is not None

    # Check that temperature values are rounded to 1 decimal place
    if "temp" in df_interpolated.columns:
        for temp_val in df_interpolated["temp"].dropna():
            # Check that values have at most 1 decimal place
            # by converting to string and checking decimal places
            temp_str = str(float(temp_val))
            if "." in temp_str:
                decimal_part = temp_str.split(".")[1]
                assert len(decimal_part) <= 1, (
                    f"Temperature {temp_val} has more than 1 decimal place"
                )


def test_interpolate_categorical(mock_stations_database, mock_hourly_fetch):
    """
    It returns whole numbers for wind direction (vector-averaged, then
    rounded) and categorical parameters (COCO, nearest neighbor)
    """
    start = datetime(2024, 1, 10, 0, 0)
    end = datetime(2024, 1, 11, 23, 59)
    station_10637 = ms.station("10637")
    station_10635 = ms.station("10635")
    station_10532 = ms.station("10532")
    assert station_10637 is not None
    assert station_10635 is not None
    assert station_10532 is not None
    ts = ms.hourly(
        [
            station_10637,
            station_10635,
            station_10532,
        ],
        start,
        end,
    )
    point = ms.Point(50.3167, 8.5, 320)
    test_interpolated = ms.interpolate(ts, point)
    df_interpolated = test_interpolated.fetch(sources=True)

    assert df_interpolated is not None

    # Check that wind direction and categorical parameters are integers
    if "wdir" in df_interpolated.columns:
        for wdir_val in df_interpolated["wdir"].dropna():
            # WDIR should be an integer (UInt16) - check it's a whole number
            assert wdir_val == int(wdir_val), f"WDIR {wdir_val} is not an integer"

    if "coco" in df_interpolated.columns:
        for coco_val in df_interpolated["coco"].dropna():
            # COCO should be an integer (UInt8) - check it's a whole number
            assert coco_val == int(coco_val), f"COCO {coco_val} is not an integer"


def test_interpolate_sea_level_lapse_rate(mock_stations_database, mock_hourly_fetch):
    """
    Verify that lapse-rate correction is applied when elevation=0 (sea level).

    This integration test validates the fix in interpolate.py: the code must check
    `point.elevation is not None` rather than `if point.elevation` to handle
    elevation=0 correctly. Without this fix, elevation=0 would be treated as falsy
    and lapse-rate correction would be skipped.
    """
    start = datetime(2024, 1, 10, 0, 0)
    end = datetime(2024, 1, 10, 2, 0)  # Just 3 hours for quick test

    # Get stations with known elevations from fixtures
    # Station 10637: elevation 111m
    # Station 10532: elevation 186m
    # Station 10635: elevation 805m
    station_10637 = ms.station("10637")
    station_10635 = ms.station("10635")
    station_10532 = ms.station("10532")

    assert station_10637 is not None
    assert station_10635 is not None
    assert station_10532 is not None

    ts = ms.hourly(
        [station_10637, station_10635, station_10532],
        start,
        end,
    )

    # Create point at sea level (elevation=0)
    point_sea_level = ms.Point(50.3167, 8.5, elevation=0)

    # Interpolate WITHOUT lapse rate to get baseline
    ts_no_lapse = ms.interpolate(
        ts,
        point_sea_level,
        lapse_rate=None,  # Disable lapse rate
    )
    df_no_lapse = ts_no_lapse.fetch()

    # Interpolate WITH lapse rate enabled (default=6.5 C/km)
    ts_with_lapse = ms.interpolate(
        ts,
        point_sea_level,
        lapse_rate=6.5,
    )
    df_with_lapse = ts_with_lapse.fetch()

    # Both should return data
    assert df_no_lapse is not None
    assert df_with_lapse is not None
    assert len(df_no_lapse) > 0
    assert len(df_with_lapse) > 0

    # Verify temperature data is available in fixtures
    assert "temp" in df_no_lapse.columns, "Temperature data missing from mock fixtures"
    assert "temp" in df_with_lapse.columns, (
        "Temperature data missing from mock fixtures"
    )

    temps_no_lapse = df_no_lapse["temp"].dropna()
    temps_with_lapse = df_with_lapse["temp"].dropna()

    assert len(temps_no_lapse) > 0, "Expected temperature data without lapse rate"
    assert len(temps_with_lapse) > 0, "Expected temperature data with lapse rate"

    # Key assertion: temperatures with lapse-rate correction should be DIFFERENT
    # from those without. Since stations are at 111m, 186m, 805m (all above sea level),
    # the lapse-rate adjustment should make sea-level temperatures WARMER.
    #
    # If elevation=0 was incorrectly treated as falsy, both results would be identical.

    # Calculate mean temperatures
    mean_no_lapse = temps_no_lapse.mean()
    mean_with_lapse = temps_with_lapse.mean()

    # With lapse rate correction at sea level (lower than stations),
    # temperatures should be warmer. The difference should be noticeable.
    assert mean_with_lapse > mean_no_lapse, (
        f"Lapse-rate correction should make sea-level temps warmer. "
        f"Got mean_with_lapse={mean_with_lapse:.2f}, "
        f"mean_no_lapse={mean_no_lapse:.2f}"
    )

    # Verify the difference is significant. With stations at ~111-805m and
    # lapse rate 6.5°C/km, we theoretically expect roughly 0.7-5.2°C difference.
    # However, IDW interpolation may average the values, so we use a conservative
    # threshold of 0.3°C to ensure the lapse-rate correction is being applied
    # while accounting for interpolation effects.
    temp_diff = mean_with_lapse - mean_no_lapse
    assert temp_diff > 0.3, (
        f"Temperature difference {temp_diff:.2f}°C is too small. "
        f"Expected at least 0.3°C with lapse-rate correction."
    )


def _station(station_id: str) -> ms.Station:
    station = ms.station(station_id)
    assert station is not None
    return station


def _fetch(ts) -> pd.DataFrame:
    df = ts.fetch()
    assert df is not None
    return df


def _three_stations():
    return ms.hourly(
        [_station("10637"), _station("10635"), _station("10532")],
        datetime(2024, 1, 10, 0, 0),
        datetime(2024, 1, 10, 23, 59),
    )


def test_interpolate_station_at_point(mock_stations_database, mock_hourly_fetch):
    """
    A station at the exact location of the point is used as it is, even if
    the point's elevation differs a bit
    """
    ts = _three_stations()
    station = _station("10637")
    assert station.latitude is not None and station.longitude is not None
    assert station.elevation is not None
    point = ms.Point(station.latitude, station.longitude, station.elevation + 20)
    df = _fetch(ms.interpolate(ts, point, lapse_rate=None))
    observed = _fetch(ts).xs("10637", level="station")
    assert df["temp"].tolist() == observed["temp"].reindex(df.index).tolist()


def test_interpolate_thresholds_are_deprecated(
    mock_stations_database, mock_hourly_fetch
):
    """
    The nearest neighbor thresholds are deprecated, but still work
    """
    ts = _three_stations()
    point = ms.Point(50.3167, 8.5, 320)
    with pytest.deprecated_call(match="distance_threshold"):
        df = _fetch(
            ms.interpolate(ts, point, distance_threshold=None, elevation_threshold=None)
        )
    # Only the nearest station is used
    distances = {
        s: ms.utils.geo.get_distance(
            point.latitude,
            point.longitude,
            _station(s).latitude,
            _station(s).longitude,
        )
        for s in ("10637", "10635", "10532")
    }
    nearest = min(distances, key=lambda s: distances[s])
    observed = _fetch(ts).xs(nearest, level="station")
    assert df["wspd"].tolist() == observed["wspd"].reindex(df.index).tolist()


def test_interpolate_lapse_rate_threshold_is_deprecated(
    mock_stations_database, mock_hourly_fetch
):
    """
    The lapse rate threshold is deprecated, but still works: with a large
    threshold, temperatures aren't adjusted
    """
    ts = _three_stations()
    point = ms.Point(50.3167, 8.5, 0)
    with pytest.deprecated_call(match="lapse_rate_threshold"):
        df = _fetch(ms.interpolate(ts, point, lapse_rate_threshold=10000))
    unadjusted = _fetch(ms.interpolate(ts, point, lapse_rate=None))
    assert df["temp"].tolist() == unadjusted["temp"].tolist()


@pytest.mark.parametrize("model_weight", [-0.5, 2])
def test_interpolate_invalid_model_weight(
    mock_stations_database, mock_hourly_fetch, model_weight
):
    """
    model_weight must be between 0 and 1
    """
    ts = _three_stations()
    with pytest.raises(ValueError):
        ms.interpolate(ts, ms.Point(50.3167, 8.5, 320), model_weight=model_weight)


def test_interpolate_model_weight_one_without_model_data(
    mock_stations_database, mock_hourly_fetch
):
    """
    Without model data, model_weight doesn't change the result
    """
    ts = _three_stations()
    point = ms.Point(50.3167, 8.5, 320)
    default = ms.interpolate(ts, point).fetch()
    equal = ms.interpolate(ts, point, model_weight=1).fetch()
    assert default is not None and equal is not None
    assert default["temp"].equals(equal["temp"])


@pytest.mark.parametrize(
    "timezone",
    ["Europe/Berlin", "America/New_York", "Asia/Kolkata", "Asia/Kathmandu"],
)
def test_interpolate_time_zone(mock_stations_database, mock_hourly_fetch, timezone):
    """
    A time zone only changes how the times are displayed, including zones
    whose offset isn't a full hour
    """
    point = ms.Point(50.05, 8.6, 110)
    stations = [_station("10637"), _station("10635"), _station("10532")]
    start, end = pd.Timestamp("2024-01-10 06:00"), pd.Timestamp("2024-01-10 17:00")

    utc = _fetch(
        ms.interpolate(
            ms.hourly(stations, start.to_pydatetime(), end.to_pydatetime()), point
        )
    )
    # The same period in local time
    local_start, local_end = (
        t.tz_localize("UTC").tz_convert(timezone).tz_localize(None).to_pydatetime()
        for t in (start, end)
    )
    ts = ms.interpolate(
        ms.hourly(stations, local_start, local_end, timezone=timezone), point
    )
    local = _fetch(ts)

    expected = utc.tz_localize("UTC").tz_convert(timezone)
    assert local.index.tolist() == expected.index.tolist()
    pd.testing.assert_frame_equal(local, expected, check_index_type=False)

    # Filling gaps keeps the interpolated values
    filled = ts.fetch(fill=True)
    assert filled is not None
    pd.testing.assert_frame_equal(
        filled.loc[local.index], local, check_index_type=False, check_freq=False
    )
