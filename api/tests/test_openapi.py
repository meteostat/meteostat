import json

import pytest


@pytest.fixture
def schema(client) -> dict:
    return client.get("/openapi.json").json()


def _operations(schema):
    for path, item in schema["paths"].items():
        for method, operation in item.items():
            yield path, method, operation


def test_info(schema):
    assert schema["info"]["title"] == "Meteostat API"
    assert "problem details" in schema["info"]["description"]
    assert {tag["name"] for tag in schema["tags"]} == {
        "Weather stations",
        "Points",
        "Meta information",
        "Health",
    }


def test_all_endpoints(schema):
    assert set(schema["paths"]) == {
        "/health",
        "/parameters",
        "/providers",
        "/stations",
        "/stations/{station}",
        "/stations/{station}/inventory",
        "/stations/{station}/hourly",
        "/stations/{station}/daily",
        "/stations/{station}/monthly",
        "/stations/{station}/annual",
        "/stations/{station}/normals",
        "/stations/{station}/trends",
        "/stations/{station}/reference",
        "/point/hourly",
        "/point/daily",
        "/point/monthly",
        "/point/annual",
        "/point/normals",
        "/point/reference",
    }


def test_operations_are_documented(schema):
    for path, method, operation in _operations(schema):
        name = f"{method.upper()} {path}"
        assert operation.get("summary"), name
        assert operation.get("description"), name
        assert operation.get("tags"), name
        for parameter in operation.get("parameters", []):
            assert parameter.get("description"), f"{name}: {parameter['name']}"


def test_error_responses(schema):
    for path, method, operation in _operations(schema):
        responses = operation["responses"]
        assert "422" not in responses
        if path == "/health":
            continue
        assert "application/problem+json" in responses["400"]["content"], path
        if path.startswith("/stations/"):
            assert "404" in responses, path
    assert "HTTPValidationError" not in json.dumps(schema)


def test_examples(schema):
    stations = schema["paths"]["/stations"]["get"]
    lat = next(p for p in stations["parameters"] if p["name"] == "lat")

    assert lat["schema"]["examples"] == [50.11]
