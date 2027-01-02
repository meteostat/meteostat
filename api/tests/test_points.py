import pytest
from fastmcp.exceptions import ToolError

from meteostat_api.config import Settings
from meteostat_api.sources import PointRequest

NEARBY = ["D1424", "10640", "10641", "10637", "D3136"]


def _point_request(sources) -> tuple[PointRequest, object]:
    return sources.timeseries.requests[-1]


def test_point_daily(client, sources):
    response = client.get(
        "/point/daily?lat=50.11049&lon=8.68&start=2024-01-01&end=2024-01-02"
        "&parameters=temp,prcp"
    )
    body = response.json()

    assert response.status_code == 200
    assert body["meta"]["location"] == {
        "latitude": 50.11,
        "longitude": 8.68,
        "elevation": None,
    }
    assert [s["id"] for s in body["meta"]["stations"]] == NEARBY
    assert body["meta"]["stations"][0] == {
        "id": "D1424",
        "name": "Frankfurt  Westend",
        "distance": 2025,
    }
    assert body["meta"]["units"] == {"temp": "°C", "prcp": "mm"}
    assert [row["time"] for row in body["data"]] == ["2024-01-01", "2024-01-02"]
    point, request = _point_request(sources)
    assert point.latitude == 50.11
    # All stations within the radius are candidates, the nearest ten with
    # data are used
    assert point.stations[:5] == NEARBY
    assert len(point.stations) == 8
    assert point.limit == 10
    assert point.interpolation.lapse_rate == 6.5
    assert point.interpolation.elevation_weight == 300.0
    assert point.interpolation.power == 1.5
    assert request.parameters == ["temp", "prcp"]


@pytest.mark.parametrize("settings", [Settings(point_candidates=2)])
def test_point_candidates(client, sources):
    body = client.get(
        "/point/daily?lat=50.11&lon=8.68&start=2024-01-01&end=2024-01-02"
    ).json()

    assert _point_request(sources)[0].stations == NEARBY[:2]
    assert [s["id"] for s in body["meta"]["stations"]] == NEARBY[:2]


def test_point_hourly_with_elevation(client, sources):
    body = client.get(
        "/point/hourly?lat=50.11&lon=8.68&elevation=150&start=2024-01-01T00:00"
        "&end=2024-01-01T02:00&timezone=Europe/Berlin&parameters=temp&sources=true"
    ).json()

    assert body["meta"]["location"]["elevation"] == 150
    assert body["data"][0]["time"] == "2024-01-01T01:00:00+01:00"
    assert body["data"][0]["sources"]["temp"] == "dwd_hourly"
    assert _point_request(sources)[0].elevation == 150


def test_point_rounds_negative_zero(client):
    body = client.get(
        "/point/daily?lat=-0.0001&lon=-0.0002&start=2024-01-01&end=2024-01-01"
    ).json()

    assert body["meta"]["location"]["latitude"] == 0.0
    assert body["meta"]["location"]["longitude"] == 0.0
    assert "-0.0" not in str(body["meta"]["location"])


def test_point_monthly(client):
    body = client.get("/point/monthly?lat=50.11&lon=8.68&start=2024-01&end=2024-02")

    assert [row["time"] for row in body.json()["data"]] == ["2024-01", "2024-02"]


def test_point_annual(client):
    body = client.get("/point/annual?lat=50.11&lon=8.68&start=2022&end=2023").json()

    assert [row["time"] for row in body["data"]] == ["2022", "2023"]
    assert body["meta"]["stations"]


def test_point_without_stations(client, sources):
    count = len(sources.timeseries.requests)
    body = client.get("/point/daily?lat=0&lon=0&start=2024-01-01&end=2024-01-02").json()

    assert body["data"] == []
    assert body["meta"]["stations"] == []
    assert len(sources.timeseries.requests) == count


@pytest.mark.parametrize(
    "query, name",
    [
        ("lon=8.68", "lat"),
        ("lat=50", "lon"),
        ("lat=-91&lon=8", "lat"),
        ("lat=50&lon=8&elevation=10000", "elevation"),
        ("lat=50&lon=8&elevation=abc", "elevation"),
        ("lat=50&lon=8", "start"),
    ],
)
def test_point_invalid(client, query, name):
    response = client.get(f"/point/daily?{query}")

    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == name


def test_point_normals(client, sources):
    body = client.get("/point/normals?lat=50.11&lon=8.68&parameters=temp").json()

    assert body["meta"]["period"] == {"start": 1991, "end": 2020}
    assert body["meta"]["location"]["latitude"] == 50.11
    assert len(body["meta"]["stations"]) == 5
    assert len(body["data"]) == 12


def test_point_normals_too_short(client, sources):
    count = len(sources.timeseries.requests)
    body = client.get("/point/normals?lat=50.11&lon=8.68&start=2018&end=2020").json()

    assert body["data"] == []
    assert body["meta"]["period"] == {"start": 2018, "end": 2020}
    assert len(sources.timeseries.requests) == count


def test_point_normals_model(client, sources):
    client.get("/point/normals?lat=50.11&lon=8.68&model=false")

    assert _point_request(sources)[1].model is False


@pytest.mark.parametrize("granularity", ["daily", "monthly", "annual"])
def test_point_timezone_only_hourly(client, granularity):
    response = client.get(f"/point/{granularity}?lat=50&lon=8&timezone=UTC")

    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == "timezone"


async def test_mcp_get_weather_point(client, mcp_client):
    result = await mcp_client.call_tool(
        "get_weather",
        {
            "lat": 50.11,
            "lon": 8.68,
            "elevation": 120,
            "granularity": "daily",
            "start": "2024-01-01",
            "end": "2024-01-05",
        },
    )

    assert (
        result.structured_content
        == client.get(
            "/point/daily?lat=50.11&lon=8.68&elevation=120&start=2024-01-01&end=2024-01-05"
        ).json()
    )


async def test_mcp_get_climate_normals_point(client, mcp_client):
    result = await mcp_client.call_tool(
        "get_climate_normals", {"lat": 50.11, "lon": 8.68}
    )

    assert (
        result.structured_content
        == client.get("/point/normals?lat=50.11&lon=8.68").json()
    )


@pytest.mark.parametrize(
    "arguments, message",
    [
        ({"station": "10637", "lat": 50.1, "lon": 8.7}, "not both"),
        ({}, "Provide 'station' or 'lat' and 'lon'"),
        ({"lat": 50.1}, "'lon' is required"),
    ],
)
async def test_mcp_station_or_point(mcp_client, arguments, message):
    with pytest.raises(ToolError, match=message):
        await mcp_client.call_tool(
            "get_weather",
            {"granularity": "daily", "start": "2024-01-01", "end": "2024-01-02"}
            | arguments,
        )


def test_point_prefers_stations_at_a_similar_elevation(client, sources):
    def stations(elevation):
        url = "/point/daily?lat=50.11&lon=8.68&start=2024-01-01&end=2024-01-02"
        body = client.get(f"{url}{elevation}").json()
        distances = [s["distance"] for s in body["meta"]["stations"]]
        assert distances == sorted(distances)
        return _point_request(sources)[0].stations

    by_distance = stations("")
    records = {s: sources.stations.get(s) for s in by_distance}
    highest = max(by_distance, key=lambda s: records[s].elevation)
    assert by_distance[0] != highest
    assert stations(f"&elevation={records[highest].elevation}")[0] == highest
    assert sorted(stations("&elevation=3000")) == sorted(by_distance)


def test_point_uses_the_station_at_the_point_first(client, sources):
    station = sources.stations.get("10637")
    client.get(
        f"/point/daily?lat={station.latitude}&lon={station.longitude}&elevation=3000"
        "&start=2024-01-01&end=2024-01-02"
    )
    assert _point_request(sources)[0].stations[0] == "10637"
