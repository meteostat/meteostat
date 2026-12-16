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
    (default: all; ``id`` is always included)
    """
    selected = set(fields or FIELDS) | {"id"}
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

    Stations are searched by either ``q``, ``wmo``, ``icao`` or
    ``lat``/``lon``, which can't be combined. ``country`` and ``region``
    narrow down any search. With ``lat``/``lon``, results are sorted by
    distance and include it, otherwise they're sorted by ID.
    """
    q, country, region = _text(q), _text(country), _text(region)
    wmo, icao = _text(wmo), _text(icao)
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
    _check_search(q, wmo, icao, has_location=lat is not None)
    _check_region(country, region)
    limit = validation.integer(limit, "limit", DEFAULT_LIMIT, 1, MAX_LIMIT)
    offset = validation.integer(offset, "offset", 0, 0)
    selected = validation.fields(fields, FIELDS)

    page = context.sources.stations.search(
        StationQuery(
            q=q,
            country=country,
            region=region,
            wmo=wmo,
            icao=icao,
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


def _check_search(
    q: str | None, wmo: str | None, icao: str | None, has_location: bool
) -> None:
    """
    Raise a ValidationError if more than one way to search is used

    Combined, they'd return misleading results: e.g. a search term with
    coordinates finds stations with a matching name at any distance, but not
    the nearby stations with other names.
    """
    texts = [name for name, value in (("q", q), ("wmo", wmo), ("icao", icao)) if value]
    # The search term is 'q' in HTTP, but 'query' in MCP
    labels = {"q": "a search term", "wmo": "'wmo'", "icao": "'icao'"}
    if has_location and texts:
        raise ValidationError.param(
            texts[0],
            f"'lat' and 'lon' can't be combined with {labels[texts[0]]}. To find "
            "nearby stations, use only 'lat' and 'lon'",
        )
    if len(texts) > 1:
        raise ValidationError.param(
            texts[1],
            f"'{texts[1]}' can't be combined with {labels[texts[0]]}. Use only one "
            "of them",
        )


def _check_region(country: str | None, region: str | None) -> None:
    """
    Raise a ValidationError if an ISO 3166-2 region is in another country
    """
    if not country or not region or "-" not in region:
        return
    if region.split("-", 1)[0].upper() != country.upper():
        raise ValidationError.param(
            "region", f"Region '{region}' is not in country '{country}'"
        )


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
