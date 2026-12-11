"""
Test including and excluding model data with model= and
config.include_model_data

The code is licensed under the MIT license.
"""

from datetime import datetime, timedelta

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
        Station(id="10637", country="DE"),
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
