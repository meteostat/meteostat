import pytest
from starlette.requests import Request

from meteostat_api.http.responses import to_csv, wants_csv


def _request(accept: str | None) -> Request:
    headers = [(b"accept", accept.encode())] if accept else []
    return Request({"type": "http", "headers": headers})


@pytest.mark.parametrize(
    "accept, expected",
    [
        (None, False),
        ("*/*", False),
        ("application/json", False),
        ("text/csv", True),
        ("text/csv;q=0.5, application/json", False),
        ("text/csv, application/json;q=0.9", True),
        ("text/csv;q=0", False),
        ("text/csv;q=0.5, */*", False),
        ("text/csv, */*", True),
    ],
)
def test_wants_csv(accept, expected):
    assert wants_csv(_request(accept)) is expected


def test_to_csv():
    rows = [
        {"time": "2024-01-01", "temp": 1.5, "sources": {"temp": "dwd_daily"}},
        {"time": "2024-01-02", "temp": None, "sources": {}},
    ]

    assert to_csv(rows) == (
        "time,temp,temp_source\n2024-01-01,1.5,dwd_daily\n2024-01-02,,\n"
    )


def test_to_csv_empty():
    assert to_csv([]) == "\n"


def test_to_csv_columns():
    rows = [
        {"time": "2024-01-01", "temp": None, "prcp": 1.0, "sources": {"prcp": "a"}},
        {"time": "2024-01-02", "temp": 2.0, "prcp": 0.0, "sources": {"temp": "b"}},
    ]
    columns = ["time", "temp", "prcp", "temp_source", "prcp_source"]

    assert to_csv(rows, columns) == (
        "time,temp,prcp,temp_source,prcp_source\n"
        "2024-01-01,,1.0,,a\n"
        "2024-01-02,2.0,0.0,b,\n"
    )
    assert to_csv([], columns) == "time,temp,prcp,temp_source,prcp_source\n"
