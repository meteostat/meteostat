from datetime import UTC, date, datetime

import pandas as pd
import pytest
from fastmcp.exceptions import ToolError

from meteostat_api.core.catalog import Granularity, Units
from meteostat_api.core.timeseries import rows

HOURLY = "/stations/10637/hourly"


def _last_request(sources):
    return sources.timeseries.requests[-1][1]


def test_hourly(client, sources):
    response = client.get(f"{HOURLY}?start=2024-01-01&end=2024-01-01")
    body = response.json()

    assert response.status_code == 200
    assert len(body["data"]) == 24
    assert body["data"][0]["time"] == "2024-01-01T00:00:00+00:00"
    assert body["data"][-1]["time"] == "2024-01-01T23:00:00+00:00"
    assert list(body["data"][0]) == [
        "time",
        "temp",
        "rhum",
        "prcp",
        "snwd",
        "wdir",
        "wspd",
        "wpgt",
        "pres",
        "tsun",
        "cldc",
        "coco",
    ]
    assert isinstance(body["data"][0]["rhum"], int)
    assert body["meta"]["units"]["temp"] == "°C"
    assert body["meta"]["attribution"] == "Meteostat, Deutscher Wetterdienst"
    request = _last_request(sources)
    assert request.model is True
    assert request.start == datetime(2024, 1, 1, tzinfo=UTC)


def test_hourly_timezone(client, sources):
    body = client.get(
        f"{HOURLY}?start=2024-01-01T06:00&end=2024-01-01T08:00&timezone=Europe/Berlin"
        "&parameters=temp"
    ).json()

    assert [row["time"] for row in body["data"]] == [
        "2024-01-01T06:00:00+01:00",
        "2024-01-01T07:00:00+01:00",
        "2024-01-01T08:00:00+01:00",
    ]
    assert _last_request(sources).start.utcoffset().total_seconds() == 3600


def test_hourly_sources(client):
    body = client.get(
        f"{HOURLY}?start=2024-01-01T02:00&end=2024-01-01T02:00&parameters=temp,coco"
        "&sources=true"
    ).json()

    assert body["data"] == [
        {
            "time": "2024-01-01T02:00:00+00:00",
            "temp": 6.6,
            "coco": 8,
            "sources": {"temp": "dwd_hourly", "coco": "dwd_hourly"},
        }
    ]


@pytest.mark.parametrize(
    "units, temp, wspd, unit",
    [("imperial", 43.9, 12.3, "°F"), ("si", 279.75, 5.5, "K")],
)
def test_hourly_units(client, units, temp, wspd, unit):
    body = client.get(
        f"{HOURLY}?start=2024-01-01T02:00&end=2024-01-01T02:00&parameters=temp,wspd"
        f"&units={units}"
    ).json()

    assert body["data"][0]["temp"] == temp
    assert body["data"][0]["wspd"] == wspd
    assert body["meta"]["units"]["temp"] == unit


def test_model(client, sources):
    client.get(f"{HOURLY}?start=2024-01-01&end=2024-01-01&model=false")

    assert _last_request(sources).model is False


def test_empty_range(client):
    response = client.get(f"{HOURLY}?start=2020-01-01&end=2020-01-02")

    assert response.status_code == 200
    assert response.json()["data"] == []
    assert response.json()["meta"]["licenses"] == []


def test_empty_periods(client):
    # Station 10640 has no precipitation data
    url = "/stations/10640/hourly?start=2024-01-01&end=2024-01-01&parameters="

    assert client.get(f"{url}prcp").json()["data"] == []
    data = client.get(f"{url}temp,prcp").json()["data"]
    assert len(data) == 24
    assert data[0]["prcp"] is None


@pytest.mark.parametrize(
    "query, name",
    [
        ("end=2024-01-01", "start"),
        ("start=2024-01-01", "end"),
        ("start=2024-01-01&end=2024-03-01", "end"),
        ("start=2024-01-02&end=2024-01-01", "end"),
        ("start=2024-01-01&end=2024-01-01&parameters=tmin", "parameters"),
        ("start=2024-01-01&end=2024-01-01&timezone=Berlin", "timezone"),
        ("start=2024-01-01&end=2024-01-01&units=kelvin", "units"),
        ("start=2024-01-01&end=2024-01-01&model=maybe", "model"),
        ("start=noon&end=2024-01-01", "start"),
    ],
)
def test_hourly_invalid(client, query, name):
    response = client.get(f"{HOURLY}?{query}")

    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == name


def test_unknown_station(client):
    response = client.get("/stations/00000/daily?start=2024-01-01&end=2024-01-02")

    assert response.status_code == 404


def test_daily(client, sources):
    body = client.get(
        "/stations/10637/daily?start=2024-01-01&end=2024-01-03&parameters=temp,prcp"
    ).json()

    assert body["data"] == [
        {"time": "2024-01-01", "temp": 7.3, "prcp": 8.8},
        {"time": "2024-01-02", "temp": 8.6, "prcp": 7.9},
        {"time": "2024-01-03", "temp": 10.3, "prcp": 6.8},
    ]
    assert _last_request(sources).start == date(2024, 1, 1)


def test_daily_requires_dates(client):
    response = client.get("/stations/10637/daily?start=2024-01-01T00:00&end=2024-01-02")

    assert response.status_code == 400


def test_monthly(client, sources):
    body = client.get("/stations/10637/monthly?start=2024-01&end=2024-03").json()

    assert [row["time"] for row in body["data"]] == ["2024-01", "2024-02", "2024-03"]
    assert _last_request(sources).end == date(2024, 3, 31)


def test_monthly_open_range(client, sources):
    body = client.get("/stations/10637/monthly?parameters=temp").json()

    assert len(body["data"]) > 400
    assert _last_request(sources).start is None


def test_annual(client, sources):
    body = client.get(
        "/stations/10637/annual?start=2020&end=2022&parameters=temp"
    ).json()

    assert [row["time"] for row in body["data"]] == ["2020", "2021", "2022"]
    assert list(body["data"][0]) == ["time", "temp"]
    request = _last_request(sources)
    assert (request.start, request.end) == (date(2020, 1, 1), date(2022, 12, 31))


@pytest.mark.parametrize(
    "query, start, end",
    [
        ("", None, None),
        ("?start=2010", date(2010, 1, 1), None),
        ("?end=2010", None, date(2010, 12, 31)),
    ],
)
def test_annual_open_range(client, sources, query, start, end):
    response = client.get(f"/stations/10637/annual{query}")

    assert response.status_code == 200
    assert (_last_request(sources).start, _last_request(sources).end) == (start, end)


@pytest.mark.parametrize(
    "query, name",
    [
        ("start=2020-01", "start"),
        ("end=20", "end"),
        ("start=2020&end=2010", "end"),
        ("parameters=coco", "parameters"),
    ],
)
def test_annual_invalid(client, query, name):
    response = client.get(f"/stations/10637/annual?{query}")

    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == name


def test_daily_ten_years(client):
    response = client.get("/stations/10637/daily?start=2015-01-01&end=2024-12-31")

    assert response.status_code == 200


@pytest.mark.parametrize("granularity", ["daily", "monthly", "annual"])
async def test_timezone_only_hourly(client, mcp_client, granularity):
    response = client.get(
        f"/stations/10637/{granularity}?timezone=Europe/Berlin"
        + ("&start=2024-01-01&end=2024-01-02" if granularity == "daily" else "")
    )

    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == "timezone"
    with pytest.raises(ToolError) as info:
        await mcp_client.call_tool(
            "get_weather",
            {
                "station": "10637",
                "granularity": granularity,
                "start": "2024-01-01" if granularity == "daily" else None,
                "end": "2024-01-02" if granularity == "daily" else None,
                "timezone": "Europe/Berlin",
            },
        )
    assert str(info.value) == response.json()["detail"]


def test_normals(client, sources):
    body = client.get("/stations/10637/normals?parameters=temp,prcp").json()

    assert body["meta"]["period"] == {"start": 1991, "end": 2020}
    assert body["meta"]["completeness"] == 100
    assert [row["time"] for row in body["data"]] == list(range(1, 13))
    assert body["data"][0] == {"time": 1, "temp": 2.3, "prcp": 44.0}
    # The source chooses the latest period with enough data
    assert (_last_request(sources).start, _last_request(sources).end) == (None, None)


def test_normals_custom_period(client, sources):
    body = client.get("/stations/10637/normals?start=2001&end=2020").json()

    assert body["meta"]["period"] == {"start": 2001, "end": 2020}
    assert len(body["data"]) == 12
    assert _last_request(sources).start == 2001


def test_normals_too_short(client, sources):
    count = len(sources.timeseries.requests)
    body = client.get("/stations/10637/normals?start=2015&end=2020").json()

    assert body["data"] == []
    assert body["meta"]["period"] == {"start": 2015, "end": 2020}
    assert body["meta"]["completeness"] == 0
    assert len(sources.timeseries.requests) == count


@pytest.mark.parametrize("query, model", [("", True), ("?model=false", False)])
def test_normals_model(client, sources, query, model):
    client.get(f"/stations/10637/normals{query}")

    assert _last_request(sources).model is model


@pytest.mark.parametrize("query", ["start=1991", "start=2020&end=1991", "end=x"])
def test_normals_invalid(client, query):
    assert client.get(f"/stations/10637/normals?{query}").status_code == 400


async def test_mcp_get_weather(client, mcp_client):
    result = await mcp_client.call_tool(
        "get_weather",
        {
            "station": "10637",
            "granularity": "hourly",
            "start": "2024-01-01T06:00",
            "end": "2024-01-01T12:00",
            "timezone": "Europe/Berlin",
            "parameters": ["temp", "prcp"],
            "units": "imperial",
            "sources": True,
        },
    )
    http = client.get(
        f"{HOURLY}?start=2024-01-01T06:00&end=2024-01-01T12:00&timezone=Europe/Berlin"
        "&parameters=temp,prcp&units=imperial&sources=true"
    ).json()

    assert result.structured_content == http


@pytest.mark.parametrize("place", [{"station": "10637"}, {"lat": 50, "lon": 8.6}])
async def test_mcp_get_weather_years_as_numbers(mcp_client, place):
    results = [
        await mcp_client.call_tool(
            "get_weather",
            {**place, "granularity": "annual", "start": start, "end": end},
        )
        for start, end in [(2010, 2012), ("2010", "2012")]
    ]

    assert results[0].structured_content == results[1].structured_content
    assert [row["time"] for row in results[0].structured_content["data"]] == [
        "2010",
        "2011",
        "2012",
    ]


async def test_mcp_get_weather_number_as_date(mcp_client):
    with pytest.raises(ToolError, match="YYYY-MM-DD"):
        await mcp_client.call_tool(
            "get_weather",
            {"station": "10637", "granularity": "daily", "start": 2010, "end": 2012},
        )


async def test_mcp_get_weather_invalid_granularity(mcp_client):
    with pytest.raises(ToolError, match="Invalid granularity 'yearly'"):
        await mcp_client.call_tool(
            "get_weather", {"station": "10637", "granularity": "yearly"}
        )


async def test_mcp_get_weather_errors(client, mcp_client):
    with pytest.raises(ToolError) as info:
        await mcp_client.call_tool(
            "get_weather", {"station": "10637", "granularity": "daily"}
        )

    assert str(info.value) == client.get("/stations/10637/daily").json()["detail"]


async def test_mcp_get_weather_timezone_only_hourly(mcp_client):
    with pytest.raises(ToolError, match="only supported for hourly data"):
        await mcp_client.call_tool(
            "get_weather",
            {
                "station": "10637",
                "granularity": "daily",
                "start": "2024-01-01",
                "end": "2024-01-02",
                "timezone": "Europe/Berlin",
            },
        )


async def test_mcp_get_climate_normals(client, sources, mcp_client):
    result = await mcp_client.call_tool(
        "get_climate_normals",
        {"station": "10637", "start": 1991, "end": 2020, "model": False},
    )

    assert _last_request(sources).model is False
    assert (
        result.structured_content
        == client.get("/stations/10637/normals?start=1991&end=2020&model=false").json()
    )


def test_rows():
    df = pd.DataFrame(
        {
            "rhum": pd.array([80.0, None], dtype="Float64"),
            "rhum_source": ["metar", None],
            "temp": pd.array([1.25, 2.0], dtype="Float64"),
        },
        index=pd.DatetimeIndex(["2024-01-01", "2024-01-02"], name="time"),
    )

    result = rows(
        df, Granularity.DAILY, ["temp", "rhum", "prcp"], Units.METRIC, sources=True
    )

    assert [row.model_dump(exclude_unset=True) for row in result] == [
        {
            "time": "2024-01-01",
            "temp": 1.25,
            "rhum": 80,
            "prcp": None,
            "sources": {"rhum": "metar"},
        },
        {"time": "2024-01-02", "temp": 2.0, "rhum": None, "prcp": None, "sources": {}},
    ]
