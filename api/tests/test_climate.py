"""
Climate analysis over HTTP: comparisons with normals, trends and reference
stations
"""

from dataclasses import replace

import meteostat as ms
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from meteostat_api import create_app
from meteostat_api.core import catalog
from meteostat_api.core.catalog import Granularity, Units
from meteostat_api.sources import Sources, TimeSeriesData, TrendsData
from tests.conftest import wait_until_ready
from tests.fakes import FakeTimeSeriesSource, station_source

TREND = ms.Trend(1970, 2020, 0.5, 9.0, 11.5, True)


class ComparingSource(FakeTimeSeriesSource):
    """Compares with a normal of 10 units"""

    def _fetch(self, station_id, request):
        result = super()._fetch(station_id, request)
        if result.df is None:
            return result
        if request.granularity == "normals":
            period = (request.start, request.end) if request.start else (1981, 2010)
            return TimeSeriesData(
                result.df, result.completeness, normals_period=period, climate="Cfb"
            )
        if not request.normals:
            return result
        df = result.df
        df["temp_normal"] = 10.0
        df["temp_anomaly"] = (df["temp"] - 10).astype("Float64")
        df["temp_normal_source"] = "climat"
        return TimeSeriesData(df, normals_period=(1981, 2010))

    def point(self, point, request):
        return super().point(point, replace(request, normals=False))


class FakeClimateSource:
    def __init__(self):
        self.calls = []

    def trends(self, station_id, request):
        self.calls.append((station_id, request))
        df = pd.DataFrame({"temp_source": ["dwd_monthly"], "prcp_source": ["ghcnd"]})
        return TrendsData({"temp": TREND}, df)

    def reference_station(self, latitude, longitude, elevation, radius, exclude=None):
        self.calls.append((latitude, longitude, elevation, radius, exclude))
        return "10637" if exclude != "10637" else None


@pytest.fixture
def climate():
    return FakeClimateSource()


@pytest.fixture
def client(climate):
    app = create_app(
        sources=Sources(
            stations=station_source(), timeseries=ComparingSource(), climate=climate
        )
    )
    with TestClient(app) as client:
        wait_until_ready(client)
        yield client


def test_normals_of_a_time_series(client):
    url = "/stations/10637/monthly?start=2023-07&end=2023-07&parameters=temp,prcp"
    body = client.get(f"{url}&normals=true&sources=true").json()
    row = body["data"][0]

    assert body["meta"]["normals_period"] == {"start": 1981, "end": 2010}
    assert row["normals"] == {"temp": 10}
    assert row["anomalies"]["temp"] == pytest.approx(row["temp"] - 10)
    assert list(row) == [
        "time",
        "temp",
        "prcp",
        "normals",
        "anomalies",
        "sources",
    ]
    # The providers of the normals are attributed as well
    assert body["meta"]["attribution"]

    without = client.get(url).json()
    assert "normals" not in without["data"][0]
    assert "normals_period" not in without["meta"]


def test_anomalies_are_converted_without_offset(client):
    url = "/stations/10637/monthly?start=2023-07&end=2023-07&parameters=temp"
    metric = client.get(f"{url}&normals=true").json()["data"][0]
    imperial = client.get(f"{url}&normals=true&units=imperial").json()["data"][0]

    assert imperial["normals"]["temp"] == 50
    assert imperial["anomalies"]["temp"] == pytest.approx(
        metric["anomalies"]["temp"] * 1.8, abs=0.002
    )


def test_normals_keep_their_precision(client, monkeypatch):
    def fetch(self, station_id, request):
        df = FakeTimeSeriesSource._fetch(self, station_id, request).df
        df["prcp_normal"], df["prcp_anomaly"] = 1.419, -1.419
        return TimeSeriesData(df, normals_period=(1991, 2020))

    monkeypatch.setattr(ComparingSource, "_fetch", fetch)
    url = "/stations/10637/daily?start=2024-01-01&end=2024-01-01&parameters=prcp"
    row = client.get(f"{url}&normals=true&units=imperial").json()["data"][0]
    assert row["normals"]["prcp"] == pytest.approx(0.056)


def test_source_without_comparisons():
    """Replaced sources don't have to support comparisons"""
    app = create_app(
        sources=Sources(stations=station_source(), timeseries=FakeTimeSeriesSource())
    )
    with TestClient(app) as client:
        wait_until_ready(client)
        url = "/stations/10637/monthly?start=2023-07&end=2023-07&normals=true"
        body = client.get(url).json()
        assert body["meta"]["normals_period"] is None
        assert body["data"][0]["normals"] == {}
        normals = client.get("/stations/10637/normals").json()
        assert normals["meta"]["period"] == {"start": 1991, "end": 2020}
        assert normals["meta"]["climate"] is None


def test_point_normals(client):
    point = "lat=50.11&lon=8.68"
    body = client.get(
        f"/point/monthly?{point}&start=2023-07&end=2023-07&normals=true"
    ).json()
    # The fake doesn't compare points
    assert body["meta"]["normals_period"] is None
    assert body["meta"]["stations"]
    without = client.get(f"/point/monthly?{point}&start=2023-07&end=2023-07").json()
    assert "normals_period" not in without["meta"]


def test_climate_class(client):
    assert client.get("/stations/10637/normals").json()["meta"]["climate"] == "Cfb"


def test_latest_normals_conflict_with_a_period(client):
    response = client.get("/stations/10637/normals?latest=true&start=1961&end=1990")
    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == "latest"


def test_dew_point_has_to_be_requested(client):
    url = "/stations/10637/hourly?start=2024-01-01&end=2024-01-01"
    assert "dwpt" not in client.get(url).json()["data"][0]
    body = client.get(f"{url}&parameters=dwpt,temp").json()
    assert body["meta"]["units"]["dwpt"] == "°C"
    assert client.get("/stations/10637/monthly?parameters=dwpt").status_code == 400


def test_trends(client, climate):
    body = client.get("/stations/10637/trends?start=1970&parameters=temp,prcp").json()

    assert body["meta"]["units"] == {"temp": "°C"}
    # Without the providers of parameters which have no trend
    assert body["meta"]["attribution"] == "Meteostat, Deutscher Wetterdienst"
    assert len(body["meta"]["licenses"]) == 1
    assert body["data"] == [
        {
            "parameter": "temp",
            "start": 1970,
            "end": 2020,
            "slope": 0.5,
            "start_value": 9.0,
            "end_value": 11.5,
            "significant": True,
        }
    ]
    station, request = climate.calls[0]
    assert station == "10637"
    assert request.start.year == 1970
    assert request.end is None


def test_trends_units(client):
    url = "/stations/10637/trends?units=imperial"
    trend = client.get(url).json()["data"][0]
    assert trend["slope"] == pytest.approx(0.9)
    assert trend["start_value"] == pytest.approx(48.2)


@pytest.mark.parametrize("path", ["trends", "reference"])
def test_unknown_station(client, path):
    assert client.get(f"/stations/00000/{path}").status_code == 404


def test_point_reference(client, climate):
    response = client.get("/point/reference?lat=50.11&lon=8.68&elevation=112")
    station = response.json()["data"]

    assert climate.calls == [(50.11, 8.68, 112, 100000, None)]
    assert station["id"] == "10637"
    assert station["distance"] > 0
    assert "max-age" in response.headers["cache-control"]


def test_point_reference_requires_a_point(client):
    assert client.get("/point/reference?lat=50.11").status_code == 400


def test_station_reference(client):
    assert client.get("/stations/D1424/reference").json()["data"]["id"] == "10637"
    # Never the station itself
    assert client.get("/stations/10637/reference").json() == {"meta": {}, "data": None}


@pytest.mark.parametrize(
    "parameter, units, factor",
    [
        ("temp", Units.METRIC, 1),
        ("temp", Units.IMPERIAL, 1.8),
        ("temp", Units.SI, 1),
        ("prcp", Units.IMPERIAL, 1 / 25.4),
        ("pres", Units.IMPERIAL, 1),
    ],
)
def test_scale(parameter, units, factor):
    scale = catalog.scale(parameter, Granularity.MONTHLY, units)
    assert scale == pytest.approx(factor, rel=1e-3)
