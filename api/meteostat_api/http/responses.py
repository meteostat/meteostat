"""
Response formatting

Time series endpoints return JSON or, when requested with
``Accept: text/csv``, CSV.
"""

import csv
import io
from typing import Any

from fastapi import Request
from fastapi.responses import JSONResponse, Response

from meteostat_api.core.models import DataResponse
from meteostat_api.core.models import Response as CoreResponse
from meteostat_api.core.models import dump

CSV = "text/csv"
JSON = "application/json"

# OpenAPI documentation of CSV responses
CSV_RESPONSE: dict[int | str, dict[str, Any]] = {
    200: {
        "content": {
            CSV: {
                "schema": {"type": "string"},
                "example": "time,temp,prcp\n2024-01-01,7.3,2.1\n",
            }
        },
        "description": "JSON, or CSV when requested with `Accept: text/csv`",
    }
}


def _media_ranges(accept: str) -> list[tuple[str, float]]:
    """
    Parse an Accept header into media ranges with their quality
    """
    ranges = []
    for part in accept.split(","):
        items = [item.strip() for item in part.split(";")]
        media = items[0].lower()
        if not media:
            continue
        quality = 1.0
        for item in items[1:]:
            if item.startswith("q="):
                try:
                    quality = float(item[2:])
                except ValueError:
                    quality = 0.0
        ranges.append((media, quality))
    return ranges


def wants_csv(request: Request) -> bool:
    """
    Whether the client prefers CSV over JSON
    """
    accept = request.headers.get("accept")
    if not accept:
        return False
    ranges = _media_ranges(accept)
    csv_quality = max((q for m, q in ranges if m == CSV), default=0.0)
    json_quality = max(
        (q for m, q in ranges if m in (JSON, "application/*", "*/*")), default=0.0
    )
    return csv_quality > 0 and csv_quality >= json_quality


def _flatten(row: dict[str, Any]) -> dict[str, Any]:
    """
    Flatten a data row for CSV: ``sources`` becomes ``<parameter>_source``
    """
    flat = {key: value for key, value in row.items() if key != "sources"}
    for parameter, source in (row.get("sources") or {}).items():
        flat[f"{parameter}_source"] = source
    return flat


def to_csv(rows: list[dict[str, Any]], columns: list[str] | None = None) -> str:
    """
    Convert data rows to CSV

    With ``columns``, the CSV has exactly these columns (and a header even
    without rows). Otherwise, columns are in order of appearance.
    """
    flat = [_flatten(row) for row in rows]
    if columns is None:
        columns = []
        for row in flat:
            for key in row:
                if key not in columns:
                    columns.append(key)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=columns, lineterminator="\n")
    writer.writeheader()
    writer.writerows(flat)
    return buffer.getvalue()


def respond(
    request: Request, response: CoreResponse, csv_allowed: bool = False
) -> Response:
    """
    Serialize a core response as JSON, or as CSV if allowed and requested
    """
    body = dump(response)
    headers = cache_headers(response.max_age)
    if csv_allowed and wants_csv(request):
        data = body.get("data") or []
        columns = response.columns if isinstance(response, DataResponse) else None
        return Response(
            to_csv(data, columns), media_type=f"{CSV}; charset=utf-8", headers=headers
        )
    return JSONResponse(body, headers=headers)


NO_STORE = {"Cache-Control": "no-store"}


def cache_headers(max_age: int | None) -> dict[str, str]:
    """
    Cache-Control header for a caching hint of the core
    """
    if max_age is None:
        return {}
    if max_age <= 0:
        return dict(NO_STORE)
    return {"Cache-Control": f"public, max-age={max_age}"}
