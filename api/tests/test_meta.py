import pandas as pd
import pytest
from fastmcp.exceptions import ToolError
from meteostat.utils.conversions import CONVERSION_MAPPINGS

from meteostat_api.core import catalog
from meteostat_api.core.catalog import Granularity, Units
from meteostat_api.core.meta import data_meta, providers_of


def test_unit_labels_cover_library_conversions():
    for unit, systems in CONVERSION_MAPPINGS.items():
        for system in systems:
            assert Units(str(system)) in catalog.UNIT_LABELS[str(unit)]


def test_parameters(client):
    response = client.get("/parameters")
    data = response.json()["data"]
    temp = [p for p in data if p["id"] == "temp"]

    assert response.status_code == 200
    assert response.json()["meta"] == {}
    assert temp[0] == {
        "id": "temp",
        "granularity": "hourly",
        "name": "Air Temperature",
        "unit": "°C",
        "type": "float",
    }
    assert [(p["granularity"], p["name"]) for p in temp[1:3]] == [
        ("daily", "Mean Air Temperature"),
        ("monthly", "Mean Air Temperature"),
    ]
    for granularity in catalog.PARAMETERS:
        assert [p["id"] for p in data if p["granularity"] == granularity] == (
            catalog.allowed_parameters(granularity)
        )


@pytest.mark.parametrize(
    "units, expected", [("imperial", "°F"), ("si", "K"), ("metric", "°C")]
)
def test_parameters_units(client, units, expected):
    data = client.get(f"/parameters?units={units}").json()["data"]

    assert data[0]["unit"] == expected


def test_parameters_invalid_units(client):
    response = client.get("/parameters?units=scientific")

    assert response.status_code == 400
    assert response.json()["invalid_params"][0]["name"] == "units"


def test_providers(client):
    data = client.get("/providers").json()["data"]
    dwd = next(p for p in data if p["id"] == "dwd_hourly")
    metar = next(p for p in data if p["id"] == "metar")

    assert dwd["name"] == "DWD Hourly"
    assert dwd["granularity"] == "hourly"
    assert dwd["grade"] == "record"
    assert dwd["countries"] == ["DE"]
    assert isinstance(dwd["requires"], list)
    assert dwd["license"]["attribution"] == "Deutscher Wetterdienst"
    assert dwd["license"]["commercial"] is True
    assert metar["license"] == {
        "name": None,
        "url": None,
        "commercial": True,
        "attribution": None,
    }


async def test_mcp_list_parameters(client, mcp_client):
    result = await mcp_client.call_tool("list_parameters", {"units": "imperial"})

    assert result.structured_content == client.get("/parameters?units=imperial").json()


async def test_mcp_list_parameters_invalid_units(client, mcp_client):
    with pytest.raises(ToolError) as info:
        await mcp_client.call_tool("list_parameters", {"units": "x"})

    http = client.get("/parameters?units=x").json()
    assert str(info.value) == http["detail"]


async def test_mcp_list_providers(client, mcp_client):
    result = await mcp_client.call_tool("list_providers", {})

    assert result.structured_content == client.get("/providers").json()


def test_data_meta():
    meta = data_meta(
        ["temp", "prcp", "coco"],
        Granularity.HOURLY,
        Units.IMPERIAL,
        ["dwd_hourly", "dwd_poi", "metar", "eccc_hourly", "unknown"],
    )

    assert meta.units == {"temp": "°F", "prcp": "in"}
    assert meta.attribution == (
        "Meteostat, Deutscher Wetterdienst, Environment and Climate Change Canada"
    )
    assert [license.name for license in meta.licenses] == [
        "CC BY 4.0",
        "Environment and Climate Change Canada Data Servers End-use Licence",
    ]


def test_data_meta_without_providers():
    meta = data_meta(["temp"], Granularity.DAILY, Units.METRIC, [])

    assert meta.attribution == "Meteostat"
    assert meta.licenses == []


def test_providers_of():
    df = pd.DataFrame(
        {
            "temp": [1.0, 2.0],
            "temp_source": ["dwd_hourly metar", None],
            "prcp_source": ["dwd_poi", "dwd_hourly"],
        }
    )

    assert providers_of(df) == ["dwd_hourly", "dwd_poi", "metar"]
    assert providers_of(None) == []


def test_condition_codes(client):
    data = client.get("/parameters").json()["data"]
    coco = next(p for p in data if p["id"] == "coco")
    temp = next(p for p in data if p["id"] == "temp")

    assert coco["codes"]["1"] == "Clear"
    assert coco["codes"]["27"] == "Storm"
    assert len(coco["codes"]) == 27
    assert "codes" not in temp


async def test_mcp_descriptions_per_tool(mcp_client):
    tools = {tool.name: tool for tool in await mcp_client.list_tools()}

    def described(tool: str, argument: str) -> str:
        return tools[tool].input_schema["properties"][argument]["description"]

    assert "normals: temp" in described("get_climate_normals", "parameters")
    assert "daily:" not in described("get_climate_normals", "parameters")
    assert "distance" not in described("get_station", "fields")
