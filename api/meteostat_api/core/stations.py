"""
Weather stations: search, lookup and inventory
"""

from typing import TypeVar

from meteostat_api.core import caching, validation
from meteostat_api.core.context import Context
from meteostat_api.core.errors import NotFoundError, ValidationError
from meteostat_api.core.models import (
    EmptyMeta,
    InventoryResponse,
    InventoryRow,
    Station,
    StationListMeta,
    StationListResponse,
    StationResponse,
    StationWithInventory,
    StationWithInventoryResponse,
)
from meteostat_api.core.validation import ListValue
from meteostat_api.sources import StationQuery, StationRecord

FIELDS = [
    "id",
    "name",
    "names",
    "country",
    "region",
    "latitude",
    "longitude",
    "elevation",
    "timezone",
    "identifiers",
    "distance",
]

# Fields included by default (names only through ``fields``)
DEFAULT_FIELDS = [field for field in FIELDS if field != "names"]

StationT = TypeVar("StationT", bound=Station)

DEFAULT_LIMIT = 10
MAX_LIMIT = 100


def require_station(context: Context, station_id: str) -> StationRecord:
    """
    Get a station or raise NotFoundError
    """
    station_id = station_id.strip()
    record = context.sources.stations.get(station_id) if station_id else None
    if record is None:
        raise NotFoundError(f"Unknown weather station '{station_id}'")
    return record


def to_station(
    record: StationRecord,
    fields: list[str] | None = None,
    model: type[StationT] = Station,  # type: ignore[assignment]
) -> StationT:
    """
    Convert a station record to the response model, with the given fields
    (``id`` is always included)
    """
    selected = set(fields or DEFAULT_FIELDS) | {"id"}
    values = {
        "id": record.id,
        "name": record.name,
        "names": dict(record.names),
        "country": record.country,
        "region": record.region,
        "latitude": record.latitude,
        "longitude": record.longitude,
        "elevation": record.elevation,
        "timezone": record.timezone,
        "identifiers": dict(record.identifiers),
    }
    if record.distance is not None:
        values["distance"] = record.distance
    return model(**{key: value for key, value in values.items() if key in selected})


def find_stations(
    context: Context,
    q: str | None = None,
    country: str | None = None,
    region: str | None = None,
    wmo: str | None = None,
    icao: str | None = None,
    lat: float | None = None,
    lon: float | None = None,
    radius: int | None = None,
    limit: int | None = None,
    offset: int | None = None,
    fields: ListValue = None,
) -> StationListResponse:
    """
    Search weather stations

    Filters can be combined. With ``lat``/``lon``, results are sorted by
    distance and include it, otherwise they're sorted by ID.
    """
    lat = validation.latitude(lat)
    lon = validation.longitude(lon)
    if lon is not None and lat is None:
        raise ValidationError.param("lat", "'lon' requires 'lat'")
    if lat is not None and lon is None:
        raise ValidationError.param("lon", "'lat' requires 'lon'")
    if radius is not None and lat is None:
        raise ValidationError.param("radius", "'radius' requires 'lat' and 'lon'")
    if radius is not None:
        radius = validation.integer(radius, "radius", 0, minimum=1)
    limit = validation.integer(limit, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
    offset = validation.integer(offset, "offset", 0, 0)
    selected = validation.fields(fields, FIELDS)

    page = context.sources.stations.search(
        StationQuery(
            q=_text(q),
            country=_text(country),
            region=_text(region),
            wmo=_text(wmo),
            icao=_text(icao),
            latitude=lat,
            longitude=lon,
            radius=radius,
            limit=limit,
            offset=offset,
        )
    )
    return StationListResponse(
        meta=StationListMeta(total=page.total, limit=limit, offset=offset),
        data=[to_station(record, selected) for record in page.items],
    ).cache(caching.STATIONS)


def _text(value: str | None) -> str | None:
    if value is None:
        return None
    value = value.strip()
    return value or None


def inventory_rows(context: Context, station_id: str) -> list[InventoryRow]:
    """
    A station's inventory rows
    """
    return [
        InventoryRow(
            provider=record.provider,
            parameter=record.parameter,
            start=record.start.isoformat() if record.start else None,
            end=record.end.isoformat() if record.end else None,
            completeness=record.completeness,
        )
        for record in context.sources.stations.inventory(station_id)
    ]


def get_station(
    context: Context, station_id: str, fields: ListValue = None
) -> StationResponse:
    """
    Get a weather station
    """
    selected = validation.fields(fields, FIELDS)
    record = require_station(context, station_id)
    return StationResponse(meta=EmptyMeta(), data=to_station(record, selected)).cache(
        caching.STATIONS
    )


def get_station_with_inventory(
    context: Context,
    station_id: str,
    fields: ListValue = None,
    inventory: bool = False,
) -> StationWithInventoryResponse:
    """
    Get a weather station, optionally with its inventory (MCP)
    """
    selected = validation.fields(fields, FIELDS)
    record = require_station(context, station_id)
    station = to_station(record, selected, StationWithInventory)
    if inventory:
        station.inventory = inventory_rows(context, record.id)
    max_age = caching.INVENTORY if inventory else caching.STATIONS
    return StationWithInventoryResponse(meta=EmptyMeta(), data=station).cache(max_age)


def get_inventory(context: Context, station_id: str) -> InventoryResponse:
    """
    Get a weather station's inventory, sorted by provider and parameter
    """
    record = require_station(context, station_id)
    return InventoryResponse(
        meta=EmptyMeta(), data=inventory_rows(context, record.id)
    ).cache(caching.INVENTORY)
