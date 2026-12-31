"""
Data source interfaces

The core reads all data through these protocols. Extensions can replace the
default implementations (see ``Sources``). Time series are exchanged as
pandas DataFrames in metric units, indexed by ``time``, with one column per
parameter and one ``<parameter>_source`` column per parameter that names
the provider(s) of each value.
"""

from dataclasses import dataclass, field
from datetime import date, datetime
from typing import Protocol, runtime_checkable

import pandas as pd
from meteostat import Trend


@dataclass(frozen=True)
class StationRecord:
    """
    A weather station
    """

    id: str
    name: str | None = None  # English name
    names: dict[str, str] = field(default_factory=dict)  # Non-English names
    country: str | None = None  # ISO 3166-1 alpha-2 country code
    region: str | None = None  # Region code (ISO 3166-2 subdivision)
    latitude: float | None = None
    longitude: float | None = None
    elevation: int | None = None  # Meters
    timezone: str | None = None  # IANA time zone
    identifiers: dict[str, str] = field(default_factory=dict)  # e.g. wmo, icao
    distance: int | None = None  # Meters, for searches around a point


@dataclass(frozen=True)
class StationQuery:
    """
    Filters, sorting and pagination of a station search

    With ``latitude``/``longitude``, results are sorted by distance (within
    ``radius`` meters, if given), otherwise by ID.
    """

    q: str | None = None
    country: str | None = None
    region: str | None = None
    wmo: str | None = None
    icao: str | None = None
    latitude: float | None = None
    longitude: float | None = None
    radius: int | None = None
    limit: int | None = 10  # None: all
    offset: int = 0


@dataclass(frozen=True)
class StationPage:
    """
    A page of station search results
    """

    total: int  # Number of matches, regardless of limit and offset
    items: list[StationRecord]


@dataclass(frozen=True)
class InventoryRecord:
    """
    Data availability of a station for one provider and parameter
    """

    provider: str
    parameter: str
    start: date | None
    end: date | None
    completeness: int | None  # Percent


@runtime_checkable
class StationSource(Protocol):
    """
    Weather station meta data and inventories
    """

    def get(self, station_id: str) -> StationRecord | None:
        """
        Get a station by ID, or None if it doesn't exist
        """
        ...

    def search(self, query: StationQuery) -> StationPage:
        """
        Search stations
        """
        ...

    def nearby(
        self, latitude: float, longitude: float, radius: int, limit: int | None = None
    ) -> list[StationRecord]:
        """
        Get the stations closest to a point within a radius (meters),
        ordered by distance, with ``distance`` set (all of them without
        ``limit``)
        """
        ...

    def inventory(self, station_id: str) -> list[InventoryRecord]:
        """
        Get a station's inventory, sorted by provider and parameter
        """
        ...


@dataclass(frozen=True)
class TimeSeriesRequest:
    """
    A time series request

    ``start`` and ``end`` are inclusive. Hourly: aware datetimes. Daily,
    monthly and annual: dates (monthly and annual: first and last day of the
    months or years), which may be None for monthly and annual data (no
    limit). Normals: years, or None for the latest reference period with
    enough data.

    With ``normals``, time series are compared with the latest climate
    normals: the DataFrame has the additional columns ``<parameter>_normal``,
    ``<parameter>_anomaly`` (difference from the normal) and
    ``<parameter>_normal_source`` for parameters which have normals.
    """

    granularity: str  # hourly, daily, monthly, annual or normals
    parameters: list[str]
    start: datetime | date | int | None = None
    end: datetime | date | int | None = None
    model: bool = True  # Include model data
    normals: bool = False  # Compare with climate normals


@dataclass(frozen=True)
class Interpolation:
    """
    Interpolation settings of point data (see ``ms.interpolate()``)
    """

    elevation_weight: float
    power: float
    lapse_rate: float


@dataclass(frozen=True)
class PointRequest:
    """
    A location and the candidate stations to interpolate from

    ``stations`` are the candidate stations within the radius, ordered by
    distance (at most ``MS_API_POINT_CANDIDATES``).
    Sources check them in order of distance and interpolate the nearest ``limit``
    stations which have data for the request (fewer if there aren't enough).
    Without ``interpolation``, the library's defaults apply.
    """

    latitude: float
    longitude: float
    elevation: int | None
    stations: list[str]
    limit: int = 5
    interpolation: Interpolation | None = None


@dataclass(frozen=True)
class TimeSeriesData:
    """
    Time series data

    ``df`` is None if there's no data. Hourly data is indexed by UTC
    timestamps, daily and monthly data by dates, normals by month (1-12).
    For normals, ``completeness`` is the share of available monthly values
    in the requested period, in percent.
    For point data, ``stations`` are the IDs of the stations used.
    ``normals_period`` is the reference period (years) of climate normals and
    of comparisons with them, None if there are none. ``climate`` is the
    Köppen-Geiger climate class of climate normals.
    """

    df: pd.DataFrame | None
    completeness: int | None = None
    stations: list[str] | None = None
    normals_period: tuple[int, int] | None = None
    climate: str | None = None


@runtime_checkable
class TimeSeriesSource(Protocol):
    """
    Hourly, daily and monthly data and climate normals
    """

    def station(self, station_id: str, request: TimeSeriesRequest) -> TimeSeriesData:
        """
        Get a station's time series
        """
        ...

    def point(self, point: PointRequest, request: TimeSeriesRequest) -> TimeSeriesData:
        """
        Get a time series for a location, interpolated from nearby stations
        """
        ...


@dataclass
class TrendsData:
    """
    Linear trends of a station's annual data
    """

    # In metric units, by parameter (only those with enough data)
    trends: dict[str, Trend]
    # The annual data with its ``<parameter>_source`` columns, which tell the
    # providers to attribute
    df: pd.DataFrame | None = None


@runtime_checkable
class ClimateSource(Protocol):
    """
    Climate analysis: trends and stations with long records
    """

    def trends(self, station_id: str, request: TimeSeriesRequest) -> TrendsData:
        """
        Get the linear trends of a station's annual data
        """
        ...

    def reference_station(
        self,
        latitude: float,
        longitude: float,
        elevation: int | None,
        radius: int,
        exclude: str | None = None,
    ) -> str | None:
        """
        Get the ID of a station with a long record near a location, if any
        """
        ...


@runtime_checkable
class Loadable(Protocol):
    """
    A data source which loads data at startup

    ``load()`` is called in a background thread at startup. The instance is
    ready once all sources are loaded.
    """

    def load(self) -> None:
        """
        Load the data, raising an exception on failure
        """
        ...
