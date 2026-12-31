"""
Parity: for each MCP tool, the result matches the HTTP response for the same
request, including meta data and errors
"""

import pytest
from fastmcp.exceptions import ToolError

CASES = [
    (
        "get_weather",
        {
            "station": "10637",
            "granularity": "monthly",
            "start": "2020-01",
            "normals": True,
        },
        "/stations/10637/monthly?start=2020-01&normals=true",
    ),
    (
        "get_climate_normals",
        {"station": "10637", "start": 1991, "end": 2010},
        "/stations/10637/normals?start=1991&end=2010",
    ),
    ("list_parameters", {}, "/parameters"),
    ("list_parameters", {"units": "si"}, "/parameters?units=si"),
    ("list_providers", {}, "/providers"),
    ("find_stations", {}, "/stations"),
    (
        "find_stations",
        {"query": "offenbach", "region": "DE-HE", "limit": 1, "offset": 1},
        "/stations?q=offenbach&region=DE-HE&limit=1&offset=1",
    ),
    (
        "find_stations",
        {"lat": 50.11, "lon": 8.68, "radius": 5000, "fields": ["id", "distance"]},
        "/stations?lat=50.11&lon=8.68&radius=5000&fields=id,distance",
    ),
    ("find_stations", {"wmo": "10637"}, "/stations?wmo=10637"),
    ("find_stations", {"icao": "EGLL"}, "/stations?icao=EGLL"),
    ("get_station", {"station": "10637"}, "/stations/10637"),
    (
        "get_station",
        {"station": "10637", "fields": ["name", "names"]},
        "/stations/10637?fields=name,names",
    ),
    (
        "get_weather",
        {
            "station": "10637",
            "granularity": "hourly",
            "start": "2024-01-01",
            "end": "2024-01-02",
            "model": False,
        },
        "/stations/10637/hourly?start=2024-01-01&end=2024-01-02&model=false",
    ),
    (
        "get_weather",
        {
            "station": "D1424",
            "granularity": "daily",
            "start": "2024-01-01",
            "end": "2024-01-31",
            "units": "imperial",
            "sources": True,
        },
        (
            "/stations/D1424/daily?start=2024-01-01&end=2024-01-31&units=imperial"
            "&sources=true"
        ),
    ),
    (
        "get_weather",
        {"station": "10637", "granularity": "monthly", "start": "2020-01"},
        "/stations/10637/monthly?start=2020-01",
    ),
    (
        "get_weather",
        {
            "lat": 50.11,
            "lon": 8.68,
            "granularity": "hourly",
            "start": "2024-01-02T00:00+01:00",
            "end": "2024-01-02T06:00+01:00",
            "timezone": "America/New_York",
        },
        (
            "/point/hourly?lat=50.11&lon=8.68&start=2024-01-02T00:00%2B01:00"
            "&end=2024-01-02T06:00%2B01:00&timezone=America/New_York"
        ),
    ),
    (
        "get_weather",
        {
            "lat": 50.11,
            "lon": 8.68,
            "granularity": "monthly",
            "start": "2023-01",
            "end": "2023-12",
        },
        "/point/monthly?lat=50.11&lon=8.68&start=2023-01&end=2023-12",
    ),
    (
        "get_weather",
        {"station": "10637", "granularity": "annual", "start": "2010", "end": "2020"},
        "/stations/10637/annual?start=2010&end=2020",
    ),
    (
        "get_weather",
        {"lat": 50.11, "lon": 8.68, "granularity": "annual", "parameters": ["temp"]},
        "/point/annual?lat=50.11&lon=8.68&parameters=temp",
    ),
    ("get_climate_normals", {"station": "10637"}, "/stations/10637/normals"),
    (
        "get_climate_normals",
        {"station": "D1424", "start": 1995, "end": 2000, "units": "imperial"},
        "/stations/D1424/normals?start=1995&end=2000&units=imperial",
    ),
    (
        "get_climate_normals",
        {"lat": 50.11, "lon": 8.68, "elevation": 300, "parameters": ["tmin", "tmax"]},
        "/point/normals?lat=50.11&lon=8.68&elevation=300&parameters=tmin,tmax",
    ),
]

ERRORS = [
    (
        "get_climate_normals",
        {"station": "10637", "start": 1991, "end": 2010, "latest": True},
        "/stations/10637/normals?start=1991&end=2010&latest=true",
    ),
    ("list_parameters", {"units": "kelvin"}, "/parameters?units=kelvin"),
    ("find_stations", {"radius": 100}, "/stations?radius=100"),
    (
        "find_stations",
        {"lat": 50.11, "lon": 8.68, "query": "frankfurt"},
        "/stations?lat=50.11&lon=8.68&q=frankfurt",
    ),
    (
        "find_stations",
        {"wmo": "10637", "icao": "EDDF"},
        "/stations?wmo=10637&icao=EDDF",
    ),
    ("find_stations", {"limit": 500}, "/stations?limit=500"),
    ("find_stations", {"fields": ["foo"]}, "/stations?fields=foo"),
    ("get_station", {"station": "XXXXX"}, "/stations/XXXXX"),
    (
        "get_weather",
        {"station": "XXXXX", "granularity": "daily"},
        "/stations/XXXXX/daily",
    ),
    (
        "get_weather",
        {"station": "10637", "granularity": "hourly", "start": "2024-01-01"},
        "/stations/10637/hourly?start=2024-01-01",
    ),
    (
        "get_weather",
        {
            "station": "10637",
            "granularity": "daily",
            "start": "2000-01-01",
            "end": "2024-01-01",
        },
        "/stations/10637/daily?start=2000-01-01&end=2024-01-01",
    ),
    (
        "get_weather",
        {
            "station": "10637",
            "granularity": "daily",
            "start": "2024-01-01",
            "end": "2024-01-02",
            "parameters": ["coco"],
        },
        "/stations/10637/daily?start=2024-01-01&end=2024-01-02&parameters=coco",
    ),
    (
        "get_weather",
        {
            "lat": 95,
            "lon": 8.68,
            "granularity": "daily",
            "start": "2024-01-01",
            "end": "2024-01-02",
        },
        "/point/daily?lat=95&lon=8.68&start=2024-01-01&end=2024-01-02",
    ),
    (
        "get_climate_normals",
        {"station": "10637", "start": 1991},
        "/stations/10637/normals?start=1991",
    ),
    (
        "get_climate_normals",
        {"lat": 50.1, "lon": 8.7, "elevation": 20000},
        "/point/normals?lat=50.1&lon=8.7&elevation=20000",
    ),
]


async def test_all_tools_covered(mcp_client):
    tools = {tool.name for tool in await mcp_client.list_tools()}

    assert tools == {case[0] for case in CASES}
    # list_providers takes no arguments, so it can't fail validation
    assert tools - {"list_providers"} == {case[0] for case in ERRORS}


@pytest.mark.parametrize("tool, arguments, url", CASES)
async def test_parity(client, mcp_client, tool, arguments, url):
    http = client.get(url)
    result = await mcp_client.call_tool(tool, arguments)

    assert http.status_code == 200
    assert result.structured_content == http.json()


@pytest.mark.parametrize("tool, arguments, url", ERRORS)
async def test_error_parity(client, mcp_client, tool, arguments, url):
    http = client.get(url)
    with pytest.raises(ToolError) as info:
        await mcp_client.call_tool(tool, arguments)

    assert http.status_code in (400, 404)
    assert str(info.value) == http.json()["detail"]
