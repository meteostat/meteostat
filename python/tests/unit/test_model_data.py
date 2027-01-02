"""
Test including and excluding model data with model= and
config.include_model_data

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import pytest

import meteostat as ms
from meteostat.core.providers import provider_service
from meteostat.enumerations import Provider
from meteostat.typing import Station

# MOSMIX only serves data from today on
START = datetime.combine(datetime.now().date(), datetime.min.time())
END = START + timedelta(hours=23)


def _bulk_df(*_, **__) -> pd.DataFrame:
    """Hourly bulk data with one observed and one model row"""
    return pd.DataFrame(
        {"temp": [1.0, 2.0, 3.0]},
        index=pd.MultiIndex.from_tuples(
            [
                (START + timedelta(hours=0), "dwd_hourly"),
                (START + timedelta(hours=1), "dwd_mosmix"),
                (START + timedelta(hours=2), "dwd_hourly era5"),
            ],
            names=["time", "source"],
        ),
    )


@pytest.fixture
def providers(mocker):
    """Mock the bulk hourly and MOSMIX providers and record calls"""
    bulk = mocker.patch(
        "meteostat.providers.meteostat.hourly.fetch", side_effect=_bulk_df
    )
    mosmix = mocker.patch(
        "meteostat.providers.dwd.mosmix.fetch",
        return_value=pd.DataFrame(
            {"temp": [4.0]},
            index=pd.Index([START + timedelta(hours=3)], name="time"),
        ),
    )
    return bulk, mosmix


def _sources(model=None) -> list:
    ts = ms.hourly(
        Station(id="10637", country="DE", identifiers={"mosmix": "10637"}),
        START,
        END,
        parameters=[ms.Parameter.TEMP],
        providers=[Provider.HOURLY, Provider.DWD_MOSMIX],
        model=model,
    )
    df = ts.fetch(sources=True)
    return [] if df is None else sorted(df["temp_source"].unique())


class TestModelArgument:
    """Test the model argument of time series functions"""

    def test_included_by_default(self, providers):
        assert _sources() == ["dwd_hourly", "dwd_hourly era5", "dwd_mosmix"]
        assert providers[1].called

    def test_excluded_from_all_providers(self, providers):
        assert _sources(model=False) == ["dwd_hourly"]
        # Model data providers are not queried at all
        assert not providers[1].called

    def test_excluded_by_config(self, providers):
        with ms.config.override(include_model_data=False):
            assert _sources() == ["dwd_hourly"]

    def test_argument_beats_config(self, providers):
        with ms.config.override(include_model_data=False):
            assert "dwd_mosmix" in _sources(model=True)

    def test_normals_passes_model(self, mocker):
        monthly = mocker.patch(
            "meteostat.api.normals.monthly",
            return_value=mocker.MagicMock(fetch=lambda **_: None),
        )
        ms.normals(Station(id="10637"), model=False)
        assert monthly.call_args.kwargs["model"] is False

    @pytest.mark.parametrize(
        "func, provider, nested",
        [
            (
                ms.daily,
                Provider.DAILY_DERIVED,
                "meteostat.providers.meteostat.daily_derived.hourly",
            ),
            (
                ms.monthly,
                Provider.MONTHLY_DERIVED,
                "meteostat.providers.meteostat.monthly_derived.daily",
            ),
        ],
    )
    @pytest.mark.parametrize(
        "model, config_value, expected",
        [(False, True, False), (True, False, True), (None, False, False)],
    )
    def test_derived_providers_pass_model(
        self, mocker, func, provider, nested, model, config_value, expected
    ):
        nested_call = mocker.patch(
            nested, return_value=mocker.MagicMock(fetch=lambda **_: None)
        )
        with ms.config.override(include_model_data=config_value):
            func(
                Station(id="10637", country="DE", timezone="Europe/Berlin"),
                datetime(2024, 1, 1),
                datetime(2024, 1, 31),
                parameters=[ms.Parameter.TEMP],
                providers=[provider],
                model=model,
            ).fetch()
        assert nested_call.call_args.kwargs["model"] is expected


class TestIsModelSource:
    """Test ProviderService.is_model_source()"""

    @pytest.mark.parametrize(
        ("source", "expected"),
        [
            ("dwd_hourly", False),
            ("dwd_mosmix", True),
            ("era5", True),
            ("metno_forecast", True),
            ("dwd_hourly dwd_mosmix", True),
            ("unknown", False),
        ],
    )
    def test_sources(self, source, expected):
        assert provider_service.is_model_source(source) is expected

    def test_model_mask(self):
        sources = pd.Index(["dwd_hourly", "dwd_mosmix", "dwd_hourly", "era5"])
        mask = provider_service.model_mask(sources)
        assert mask.dtype == bool
        assert mask.tolist() == [False, True, False, True]

    def test_model_mask_empty(self):
        assert provider_service.model_mask(pd.Index([], dtype=object)).size == 0


class TestNormals:
    """
    Climate normals only use model data without enough observations
    """

    @pytest.fixture
    def normals(self, mocker):
        def calculate(observed_years, model=None, months=range(1, 13), **options):
            """Observations of 10 degrees, model data of 20 degrees in the other years"""
            times = pd.date_range("1991-01-01", "2020-12-01", freq="MS")
            observed = [t.year in observed_years and t.month in months for t in times]
            df = pd.DataFrame(
                {"temp": np.where(observed, 10.0, 20.0), "prcp": 50.0},
                index=pd.MultiIndex.from_arrays(
                    [times, np.where(observed, "dwd_monthly", "reanalysis")],
                    names=["time", "source"],
                ),
            )
            mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
            ts = ms.normals(
                "10637",
                1991,
                2020,
                parameters=[ms.Parameter.TEMP],
                model=model,
                **options,
            )
            return ts.fetch(sources=True)

        return calculate

    def test_enough_observations(self, normals):
        df = normals(range(1991, 2018))
        assert (df["temp"] == 10).all()
        assert (df["temp_source"] == "dwd_monthly").all()

    def test_not_enough_observations(self, normals):
        df = normals(range(1991, 2006))
        assert (df["temp"] == 15).all()
        assert set(df["temp_source"].iloc[0].split()) == {"dwd_monthly", "reanalysis"}

    def test_all_months_alike(self, normals):
        """A single month without enough observations: model data for all"""
        df = normals(range(1991, 2018), months=range(1, 12))
        assert df["temp"].iloc[0] == pytest.approx(11)
        assert df["temp"].iloc[11] == 20

    def test_without_observations(self, normals):
        assert (normals([])["temp"] == 20).all()
        assert (normals([], max_missing=30)["temp"] == 20).all()

    def test_few_observations_with_many_missing_years(self, normals):
        """A high max_missing doesn't make a few observed years enough"""
        df = normals(range(1991, 2014), max_missing=30)
        assert (df["temp"] > 10).all()
        assert (normals(range(1991, 2015), max_missing=30)["temp"] == 10).all()

    def test_extremes_keep_all_data(self, mocker):
        times = pd.date_range("1991-01-01", "2020-12-01", freq="MS")
        recent = [time.year > 2017 for time in times]
        df = pd.DataFrame(
            {"temp": 10.0, "txmx": np.where(recent, 39.0, 30.0)},
            index=pd.MultiIndex.from_arrays(
                [times, np.where(recent, "isd_lite metno_forecast", "dwd_monthly")],
                names=["time", "source"],
            ),
        )
        mocker.patch("meteostat.providers.meteostat.monthly.fetch", return_value=df)
        parameters = [ms.Parameter.TEMP, ms.Parameter.TXMX]
        result = ms.normals("10637", 1991, 2020, parameters=parameters).fetch(
            sources=True
        )
        assert result is not None
        assert (result["txmx"] == 39).all()
        assert (result["temp_source"] == "dwd_monthly").all()

    def test_excluded_model_data(self, normals):
        df = normals(range(1991, 2006), model=False)
        assert df is None or df["temp"].isna().all()
