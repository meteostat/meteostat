"""
Test the DWD POI provider with a local copy of a POI file

The fixture holds the first rows of the POI file of Dresden-Klotzsche (10488)
from 2026-12-07, when DWD reported 1 cm of snow.

The code is licensed under the MIT license.
"""

from datetime import datetime
from pathlib import Path

import pytest

import meteostat as ms
from meteostat.providers.dwd import poi

FIXTURE = Path(__file__).parent.parent / "fixtures" / "dwd_poi_{station}.csv"


@pytest.fixture
def local_poi(monkeypatch):
    """Read POI files from the fixtures instead of the DWD server, without cache"""
    monkeypatch.setattr(poi, "ENDPOINT", str(FIXTURE))
    monkeypatch.setattr(ms.config, "cache_enable", False)


def test_dwd_poi_snow_depth_in_cm(local_poi):
    """
    Snow depth is reported in cm and stored in cm (not converted)
    """
    df = poi.get_df("10488")

    assert df is not None
    assert df.loc[datetime(2026, 12, 7, 8), ms.Parameter.SNWD] == 1
    assert (df[ms.Parameter.SNWD] == 1).all()


def test_dwd_poi_visibility_in_m(local_poi):
    """
    Visibility is reported in km and stored in m
    """
    df = poi.get_df("10488")

    assert df is not None
    assert df[ms.Parameter.VSBY].min() >= 1000
