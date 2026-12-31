"""
Climate analysis: trends of annual data and stations with long records
"""

from meteostat_api.core import caching, catalog, timeseries
from meteostat_api.core.catalog import Granularity
from meteostat_api.core.context import Context
from meteostat_api.core.models import (
    EmptyMeta,
    ReferenceStationResponse,
    Trend,
    TrendsMeta,
    TrendsResponse,
)
from meteostat_api.core.points import point
from meteostat_api.core.stations import require_station, to_station
from meteostat_api.core.validation import ListValue

# Trends are small numbers, e.g. inches per decade
DECIMALS = 4


def station_trends(
    context: Context,
    station: str,
    start: str | None = None,
    end: str | None = None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
) -> TrendsResponse:
    """
    Get the linear trends of a weather station's annual data, for the
    parameters with enough data
    """
    record = require_station(context, station)
    opts = timeseries.options(
        context, Granularity.ANNUAL, start, end, parameters, units, model
    )
    trends = context.sources.climate.trends(record.id, opts.request)
    data = []
    for parameter in opts.parameters:
        trend = trends.get(parameter)
        if trend is None:
            continue
        # Differences are converted by a factor, as unit conversions are rounded
        factor = catalog.scale(parameter, Granularity.ANNUAL, opts.units)
        convert = catalog.converter(parameter, Granularity.ANNUAL, opts.units)
        offset = convert(0) if convert else 0
        data.append(
            Trend(
                parameter=parameter,
                start=trend.start,
                end=trend.end,
                slope=round(trend.slope * factor, DECIMALS),
                start_value=round(trend.start_value * factor + offset, DECIMALS),
                end_value=round(trend.end_value * factor + offset, DECIMALS),
                significant=trend.significant,
            )
        )
    return TrendsResponse(
        meta=TrendsMeta(
            units=catalog.units_of(
                [t.parameter for t in data], Granularity.ANNUAL, opts.units
            )
        ),
        data=data,
    ).cache(caching.NORMALS)


def _reference_station(
    context: Context,
    latitude: float,
    longitude: float,
    elevation: int | None,
    exclude: str | None = None,
) -> ReferenceStationResponse:
    station_id = context.sources.climate.reference_station(
        latitude, longitude, elevation, context.settings.point_radius, exclude
    )
    station = None
    if station_id is not None:
        # The nearby search has the distance
        nearby = context.sources.stations.nearby(
            latitude, longitude, context.settings.point_radius
        )
        station = next((to_station(s) for s in nearby if s.id == station_id), None)
    return ReferenceStationResponse(meta=EmptyMeta(), data=station).cache(
        caching.NORMALS
    )


def station_reference(context: Context, station: str) -> ReferenceStationResponse:
    """
    Get a station with a long record near another one
    """
    record = require_station(context, station)
    if record.latitude is None or record.longitude is None:
        return ReferenceStationResponse(meta=EmptyMeta(), data=None)
    return _reference_station(
        context, record.latitude, record.longitude, record.elevation, record.id
    )


def point_reference(
    context: Context,
    lat: float | None,
    lon: float | None,
    elevation: int | None,
) -> ReferenceStationResponse:
    """
    Get a station with a long record near a point
    """
    location = point(lat, lon, elevation)
    return _reference_station(
        context, location.latitude, location.longitude, location.elevation
    )
