import pytest
from fastmcp.exceptions import ToolError


def test_find_stations(client):
    response = client.get("/stations")
    body = response.json()

    assert response.status_code == 200
    assert body["meta"] == {"total": 11, "limit": 10, "offset": 0}
    assert len(body["data"]) == 10
    assert body["data"][0] == {
        "id": "03772",
        "name": "London Heathrow Airport",
        "names": {},
        "country": "GB",
        "region": "ENG",
        "latitude": 51.4833,
        "longitude": -0.45,
        "elevation": 24,
        "timezone": "Europe/London",
        "identifiers": body["data"][0]["identifiers"],
    }
    assert body["data"][0]["identifiers"]["icao"] == "EGLL"


def test_find_stations_filters(client):
    body = client.get("/stations?country=DE&q=frankfurt").json()

    assert [s["id"] for s in body["data"]] == ["10637", "D1424"]
    assert body["meta"]["total"] == 2


@pytest.mark.parametrize(
    "query, expected",
    [
        ("wmo=10637", ["10637"]),
        ("icao=EDDF", ["10637"]),
        ("region=DE-HE&limit=1", ["10637"]),
        ("q=xyz", []),
    ],
)
def test_find_stations_by(client, query, expected):
    assert [s["id"] for s in client.get(f"/stations?{query}").json()["data"]] == (
        expected
    )


@pytest.mark.parametrize(
    "query, same_as",
    [
        # Blank values count as not given
        ("lat=50.11&lon=8.68&q=&wmo=%20&icao=", "lat=50.11&lon=8.68"),
        ("country=de&region=DE-HE", "region=DE-HE"),
        ("country=DE&region=HE", "region=DE-HE"),
        ("wmo=10637&country=DE", "wmo=10637"),
    ],
)
def test_find_stations_combined(client, query, same_as):
    response = client.get(f"/stations?{query}")

    assert response.status_code == 200
    assert response.json()["data"]
    assert response.json() == client.get(f"/stations?{same_as}").json()


def test_find_stations_nearby_in_country(client):
    body = client.get("/stations?lat=50.11&lon=8.68&country=GB").json()

    assert [s["id"] for s in body["data"]] == ["03772"]
    assert body["data"][0]["distance"] > 0


def test_find_stations_nearby(client):
    body = client.get("/stations?lat=50.11&lon=8.68&radius=50000&limit=5").json()

    assert [s["id"] for s in body["data"]] == [
        "D1424",
        "10640",
        "10641",
        "10637",
        "D3136",
    ]
    assert body["data"][0]["distance"] == 2025
    assert body["meta"]["total"] == 8


def test_find_stations_pagination_and_fields(client):
    body = client.get("/stations?limit=2&offset=1&fields=name,names").json()

    assert body["meta"] == {"total": 11, "limit": 2, "offset": 1}
    assert body["data"][0] == {
        "id": "10637",
        "name": "Frankfurt Airport",
        "names": {
            "de": "Frankfurt Flughafen",
            "es": "Aeropuerto de Fráncfort",
        },
    }


@pytest.mark.parametrize(
    "query, name",
    [
        ("lon=8.68", "lat"),
        ("lat=50", "lon"),
        ("radius=1000", "radius"),
        ("lat=91&lon=0", "lat"),
        ("lat=0&lon=181", "lon"),
        ("lat=0&lon=0&radius=0", "radius"),
        ("limit=101", "limit"),
        ("limit=0", "limit"),
        ("offset=-1", "offset"),
        ("fields=foo", "fields"),
        ("lat=abc&lon=0", "lat"),
        ("lat=50.11&lon=8.68&q=frankfurt", "q"),
        ("lat=50.11&lon=8.68&wmo=10637", "wmo"),
        ("lat=50.11&lon=8.68&icao=EDDF", "icao"),
        ("lat=0&lon=0&q=frankfurt", "q"),
        ("q=frankfurt&wmo=10637", "wmo"),
        ("q=frankfurt&icao=EDDF", "icao"),
        ("wmo=10637&icao=EDDF", "icao"),
        ("country=FR&region=DE-HE", "region"),
    ],
)
def test_find_stations_invalid(client, query, name):
    response = client.get(f"/stations?{query}")

    assert response.status_code == 400
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["invalid_params"][0]["name"] == name


def test_get_station(client):
    response = client.get("/stations/10637")
    body = response.json()

    assert response.status_code == 200
    assert body["meta"] == {}
    assert body["data"]["name"] == "Frankfurt Airport"
    assert body["data"]["names"] == {
        "de": "Frankfurt Flughafen",
        "es": "Aeropuerto de Fráncfort",
    }
    assert "distance" not in body["data"]
    assert body["data"]["identifiers"]["wmo"] == "10637"


def test_get_station_fields(client):
    body = client.get("/stations/10637?fields=names").json()

    assert body["data"] == {
        "id": "10637",
        "names": {
            "de": "Frankfurt Flughafen",
            "es": "Aeropuerto de Fráncfort",
        },
    }


def test_station_ids_are_case_sensitive(client):
    assert client.get("/stations/D1424").status_code == 200
    assert client.get("/stations/d1424").status_code == 404
    assert [s["id"] for s in client.get("/stations?q=D1424").json()["data"]] == [
        "D1424"
    ]
    assert client.get("/stations?q=d1424").json()["data"] == []


def test_openapi_station_without_inventory(client):
    schemas = client.get("/openapi.json").json()["components"]["schemas"]

    assert "inventory" not in schemas["Station"]["properties"]
    assert "StationWithInventory" not in schemas


def test_get_station_unknown(client):
    response = client.get("/stations/00000")

    assert response.status_code == 404
    assert response.headers["content-type"] == "application/problem+json"
    assert response.json()["detail"] == "Unknown weather station '00000'"


def test_inventory(client):
    response = client.get("/stations/10637/inventory")
    data = response.json()["data"]
    keys = [(row["provider"], row["parameter"]) for row in data]

    assert response.status_code == 200
    assert keys == sorted(keys)
    assert data[0] == {
        "provider": "climat",
        "parameter": "prcp",
        "start": "1977-07-01",
        "end": data[0]["end"],
        "completeness": 100,
    }
    assert all(0 <= row["completeness"] <= 100 for row in data)
    assert all("station" not in row for row in data)


def test_inventory_unknown(client):
    assert client.get("/stations/00000/inventory").status_code == 404


async def test_mcp_find_stations(client, mcp_client):
    result = await mcp_client.call_tool(
        "find_stations", {"query": "frankfurt", "country": "DE"}
    )

    assert (
        result.structured_content
        == client.get("/stations?q=frankfurt&country=DE").json()
    )


async def test_mcp_find_stations_nearby(client, mcp_client):
    result = await mcp_client.call_tool(
        "find_stations", {"lat": 50.11, "lon": 8.68, "limit": 3, "fields": ["name"]}
    )

    assert (
        result.structured_content
        == client.get("/stations?lat=50.11&lon=8.68&limit=3&fields=name").json()
    )


async def test_mcp_get_station(client, mcp_client):
    result = await mcp_client.call_tool("get_station", {"station": "10637"})

    assert result.structured_content == client.get("/stations/10637").json()


async def test_mcp_get_station_with_inventory(client, mcp_client):
    result = await mcp_client.call_tool(
        "get_station", {"station": "10637", "include_inventory": True}
    )
    inventory = client.get("/stations/10637/inventory").json()["data"]

    assert result.structured_content["data"]["inventory"] == inventory


async def test_mcp_get_station_unknown(client, mcp_client):
    with pytest.raises(ToolError, match="Unknown weather station '00000'"):
        await mcp_client.call_tool("get_station", {"station": "00000"})


async def test_mcp_find_stations_invalid(client, mcp_client):
    with pytest.raises(ToolError) as info:
        await mcp_client.call_tool("find_stations", {"lon": 8.68})

    assert str(info.value) == client.get("/stations?lon=8.68").json()["detail"]
