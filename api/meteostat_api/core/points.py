"""
Point data: weather data for any location, computed from nearby weather
stations

Coordinates are rounded to 3 decimals (~110 m) before computing, so that
nearly identical coordinates return identical results. Nearby stations come from the
``StationSource``, so a replaced implementation applies automatically.
"""

from dataclasses import dataclass
from math import hypot, inf

from meteostat_api.core import timeseries, validation
from meteostat_api.core.catalog import Granularity
from meteostat_api.core.context import Context
from meteostat_api.core.errors import ValidationError
from meteostat_api.core.models import (
    Location,
    PointMeta,
    PointNormalsMeta,
    PointNormalsResponse,
    PointTimeSeriesResponse,
    StationRef,
)
from meteostat_api.core.validation import ListValue
from meteostat_api.sources import (
    Interpolation,
    PointRequest,
    StationRecord,
    TimeSeriesData,
)

DECIMALS = 3

# Elevation limits in meters
MIN_ELEVATION = -500
MAX_ELEVATION = 9000


@dataclass(frozen=True)
class Point:
    """
    A validated location
    """

    latitude: float
    longitude: float
    elevation: int | None

    @property
    def location(self) -> Location:
        return Location(
            latitude=self.latitude, longitude=self.longitude, elevation=self.elevation
        )


def point(lat: float | None, lon: float | None, elevation: int | None) -> Point:
    """
    Validate and round the coordinates of a point
    """
    if lat is None:
        raise ValidationError.param("lat", "'lat' is required")
    if lon is None:
        raise ValidationError.param("lon", "'lon' is required")
    latitude = validation.latitude(lat)
    longitude = validation.longitude(lon)
    assert latitude is not None and longitude is not None
    if elevation is not None:
        elevation = validation.integer(
            elevation, "elevation", 0, MIN_ELEVATION, MAX_ELEVATION
        )
    # + 0.0 turns -0.0 (e.g. a rounded -0.0001) into 0.0
    return Point(
        round(latitude, DECIMALS) + 0.0, round(longitude, DECIMALS) + 0.0, elevation
    )


def _refs(
    candidates: list[StationRecord], data: TimeSeriesData | None
) -> list[StationRef]:
    """
    The stations used for point data, ordered by distance
    """
    used = set(data.stations or []) if data is not None else set()
    return sorted(
        (
            StationRef(id=s.id, name=s.name, distance=s.distance or 0)
            for s in candidates
            if s.id in used
        ),
        key=lambda ref: ref.distance,
    )


def _nearby(context: Context, location: Point) -> list[StationRecord]:
    """
    The candidate stations: the nearest ``MS_API_POINT_CANDIDATES`` stations
    within the radius

    They are ordered by their distance, which includes the elevation difference
    if the point has an elevation, like the weights of the interpolation: a
    summit close to a place in the valley must not replace other stations in
    the valley.
    """
    settings = context.settings
    stations = context.sources.stations.nearby(
        location.latitude,
        location.longitude,
        settings.point_radius,
        settings.point_candidates,
    )
    elevation = location.elevation
    if elevation is None:
        return stations

    def effective_distance(station: StationRecord) -> float:
        # The data of a station at the point is used as it is
        if station.distance == 0:
            return 0
        # Without an elevation, a station has no weight in the interpolation
        if station.elevation is None:
            return inf
        difference = station.elevation - elevation
        return hypot(
            station.distance or 0, difference * settings.point_elevation_weight
        )

    return sorted(stations, key=effective_distance)


def _request(
    context: Context, location: Point, stations: list[StationRecord]
) -> PointRequest:
    settings = context.settings
    return PointRequest(
        latitude=location.latitude,
        longitude=location.longitude,
        elevation=location.elevation,
        stations=[s.id for s in stations],
        limit=settings.point_stations,
        interpolation=Interpolation(
            elevation_weight=settings.point_elevation_weight,
            power=settings.point_power,
            lapse_rate=settings.point_lapse_rate,
        ),
    )


def point_timeseries(
    context: Context,
    lat: float | None,
    lon: float | None,
    elevation: int | None,
    granularity: Granularity | str,
    start: str | None = None,
    end: str | None = None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
    timezone: str | None = None,
    sources: bool | None = None,
    anomalies: bool | None = None,
    trends: bool | None = None,
) -> PointTimeSeriesResponse:
    """
    Get hourly, daily, monthly or annual data for a point, interpolated from
    nearby stations
    """
    granularity = timeseries.parse_granularity(granularity)
    if trends:
        # The stations which contribute change over time
        raise ValidationError.param(
            "trends",
            "'trends' is only supported for weather stations. Use a single station "
            "with a long record instead of a location",
        )
    location = point(lat, lon, elevation)
    opts = timeseries.options(
        context,
        granularity,
        start,
        end,
        parameters,
        units,
        model,
        timezone,
        sources,
        anomalies,
    )
    stations = _nearby(context, location)
    data = TimeSeriesData(df=None)
    if stations:
        data = context.sources.timeseries.point(
            _request(context, location, stations), opts.request
        )
    base = timeseries.response(opts, data)
    return PointTimeSeriesResponse(
        meta=PointMeta(
            **base.meta.model_dump(exclude_unset=True),
            location=location.location,
            stations=_refs(stations, data),
        ),
        data=base.data,
    ).cache(base.max_age)


def point_normals(
    context: Context,
    lat: float | None,
    lon: float | None,
    elevation: int | None,
    start: int | str | None = None,
    end: int | str | None = None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
) -> PointNormalsResponse:
    """
    Get climate normals for a point, interpolated from nearby stations
    """
    location = point(lat, lon, elevation)
    opts = timeseries.normals_options(start, end, parameters, units, model)
    stations = _nearby(context, location)
    data = None
    if stations and not timeseries.too_short(context, opts.period):
        data = context.sources.timeseries.point(
            _request(context, location, stations), opts.request
        )
    base = timeseries.normals_response(opts, data)
    return PointNormalsResponse(
        meta=PointNormalsMeta(
            **base.meta.model_dump(exclude_unset=True),
            location=location.location,
            stations=_refs(stations, data),
        ),
        data=base.data,
    ).cache(base.max_age)


def is_point(
    station: str | None,
    lat: float | None,
    lon: float | None,
    elevation: int | None,
) -> bool:
    """
    Whether a request is for a point (``lat``/``lon``) rather than a station

    Raises ValidationError unless exactly one of them is given.
    """
    has_station = station is not None and station.strip() != ""
    has_point = lat is not None or lon is not None or elevation is not None
    if has_station and has_point:
        raise ValidationError.param(
            "station", "Provide either 'station' or 'lat'/'lon', not both"
        )
    if not has_station and not has_point:
        raise ValidationError.param("station", "Provide 'station' or 'lat' and 'lon'")
    return has_point
