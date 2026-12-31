"""
Climate analysis over HTTP: comparisons with normals and trends
"""

from dataclasses import replace

import meteostat as ms
import pandas as pd
import pytest
from fastapi.testclient import TestClient

from meteostat_api import create_app
from meteostat_api.core import catalog
from meteostat_api.core.catalog import Granularity, Units
from meteostat_api.sources import Sources, TimeSeriesData
from tests.conftest import wait_until_ready
from tests.fakes import FakeTimeSeriesSource, station_source

TREND = ms.Trend(1970, 2020, 0.5, 9.0, 11.5, True)


class ComparingSource(FakeTimeSeriesSource):
    """Compares with a normal of 10 units"""

    def __init__(self):
        super().__init__()
        self.calls = []

    def station(self, station_id, request):
        self.calls.append((station_id, request))
        return super().station(station_id, request)

    def _fetch(self, station_id, request):
        result = super()._fetch(station_id, request)
        if result.df is None:
            return result
        if request.granularity == "normals":
            period = (request.start, request.end) if request.start else (1981, 2010)
            return TimeSeriesData(
                result.df, result.completeness, normals_period=period, climate="Cfb"
            )
        if request.trends:
            return replace(result, trends={"temp": TREND})
        if not request.anomalies:
            return result
        df = result.df
        df["temp_anomaly"] = (df["temp"] - 10).astype("Float64")
        normals = pd.DataFrame(
            {"temp": 10.0, "temp_source": "gsa_monthly"}, index=range(1, 13)
        )
        return TimeSeriesData(df, normals_period=(1981, 2010), normals=normals)

    def point(self, point, request):
        return super().point(point, replace(request, anomalies=False))


@pytest.fixture
def series():
    return ComparingSource()


@pytest.fixture
def client(series):
    app = create_app(sources=Sources(stations=station_source(), timeseries=series))
    with TestClient(app) as client:
        wait_until_ready(client)
        yield client


def test_anomalies(client):
    url = "/stations/10637/monthly?start=2023-07&end=2023-07&parameters=temp,prcp"
    body = client.get(f"{url}&anomalies=true&sources=true").json()
    row = body["data"][0]

    assert body["meta"]["normals_period"] == {"start": 1981, "end": 2010}
    assert body["meta"]["normals"] == {"temp": [10] * 12}
    assert row["anomalies"] == {"temp": pytest.approx(row["temp"] - 10)}
    assert list(row) == [
        "time",
        "temp",
        "prcp",
        "anomalies",
        "sources",
    ]
    # The providers of the normals are attributed as well
    without = client.get(url).json()
    assert "GeoSphere" in body["meta"]["attribution"]
    assert "GeoSphere" not in without["meta"]["attribution"]
    assert "anomalies" not in without["data"][0]
    assert not {"normals", "normals_period"} & set(without["meta"])


def test_anomalies_are_converted_without_offset(client):
    url = "/stations/10637/monthly?start=2023-07&end=2023-07&parameters=temp"
    metric = client.get(f"{url}&anomalies=true").json()["data"][0]
    body = client.get(f"{url}&anomalies=true&units=imperial").json()
    imperial = body["data"][0]

    assert body["meta"]["normals"]["temp"] == [50] * 12
    assert imperial["anomalies"]["temp"] == pytest.approx(
        metric["anomalies"]["temp"] * 1.8, abs=0.002
    )


def test_anomalies_keep_their_precision(client, monkeypatch):
    def fetch(self, station_id, request):
        df = FakeTimeSeriesSource._fetch(self, station_id, request).df
        df["prcp_anomaly"] = -1.419
        normals = pd.DataFrame({"prcp": [44.0, None] * 6}, index=range(1, 13))
        return TimeSeriesData(df, normals_period=(1991, 2020), normals=normals)

    monkeypatch.setattr(ComparingSource, "_fetch", fetch)
    url = "/stations/10637/daily?start=2024-01-01&end=2024-01-01&parameters=prcp"
    body = client.get(f"{url}&anomalies=true&units=imperial").json()
    assert body["data"][0]["anomalies"]["prcp"] == pytest.approx(-0.056)
    january, february = body["meta"]["normals"]["prcp"][:2]
    assert january == pytest.approx(1.732, abs=0.01)
    assert february is None


def test_source_without_comparisons():
    """Replaced sources don't have to support comparisons"""
    app = create_app(
        sources=Sources(stations=station_source(), timeseries=FakeTimeSeriesSource())
    )
    with TestClient(app) as client:
        wait_until_ready(client)
        url = "/stations/10637/monthly?start=2023-07&end=2023-07&anomalies=true"
        body = client.get(url).json()
        assert body["meta"]["normals_period"] is None
        assert body["meta"]["normals"] is None
        assert body["data"][0]["anomalies"] == {}
        normals = client.get("/stations/10637/normals").json()
        assert normals["meta"]["period"] == {"start": 1991, "end": 2020}
        assert normals["meta"]["climate"] is None


def test_point_normals(client):
    point = "lat=50.11&lon=8.68"
    body = client.get(
        f"/point/monthly?{point}&start=2023-07&end=2023-07&anomalies=true"
    ).json()
    # The fake doesn't compare points
    assert body["meta"]["normals"] is None
    assert body["meta"]["normals_period"] is None
    assert body["meta"]["stations"]
    without = client.get(f"/point/monthly?{point}&start=2023-07&end=2023-07").json()
    assert "normals_period" not in without["meta"]


def test_climate_class(client):
    assert client.get("/stations/10637/normals").json()["meta"]["climate"] == "Cfb"


def test_dew_point_has_to_be_requested(client):
    url = "/stations/10637/hourly?start=2024-01-01&end=2024-01-01"
    assert "dwpt" not in client.get(url).json()["data"][0]
    body = client.get(f"{url}&parameters=dwpt,temp").json()
    assert body["meta"]["units"]["dwpt"] == "°C"
    assert client.get("/stations/10637/monthly?parameters=dwpt").status_code == 400


def test_trends(client, series):
    url = "/stations/10637/annual?start=1970&parameters=temp,prcp"
    body = client.get(f"{url}&trends=true").json()

    # Without parameters which have too few years
    assert body["meta"]["trends"] == {
        "temp": {
            "start": 1970,
            "end": 2020,
            "slope": 0.5,
            "start_value": 9.0,
            "end_value": 11.5,
            "significant": True,
        }
    }
    station, request = series.calls[-1]
    assert station == "10637"
    assert request.trends and request.start.year == 1970
    without = client.get(url).json()
    assert body["data"] == without["data"]
    assert "trends" not in without["meta"]


def test_trends_units(client):
    url = "/stations/10637/annual?units=imperial&trends=true"
    trend = client.get(url).json()["meta"]["trends"]["temp"]
    assert trend["slope"] == pytest.approx(0.9)
    assert trend["start_value"] == pytest.approx(48.2)


@pytest.mark.parametrize(
    "url, message",
    [
        ("/stations/10637/monthly?", "annual data"),
        ("/stations/10637/daily?start=2024-01-01&end=2024-01-02&", "annual data"),
        ("/point/annual?lat=50.11&lon=8.68&", "weather stations"),
    ],
)
def test_trends_are_for_annual_data_of_stations(client, url, message):
    response = client.get(f"{url}trends=true")
    assert response.status_code == 400
    assert message in response.text
    assert client.get(f"{url}trends=false").status_code == 200


def test_unknown_station(client):
    assert client.get("/stations/00000/annual?trends=true").status_code == 404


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
