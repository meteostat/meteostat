"""
Default data sources based on the Meteostat Python library

Per-request options are passed as per-call arguments (e.g. ``model=``),
never through the library's global configuration.
"""

import inspect
import logging
import os
import threading
import time
import unicodedata
from collections.abc import Callable
from dataclasses import asdict
from datetime import UTC, date, datetime, timedelta
from typing import Any

import meteostat as ms
import numpy as np
import pandas as pd

from meteostat_api.sources.base import (
    InventoryRecord,
    PointRequest,
    StationPage,
    StationQuery,
    StationRecord,
    TimeSeriesData,
    TimeSeriesRequest,
)

logger = logging.getLogger("meteostat_api")

EARTH_RADIUS = 6371000  # Mean earth radius in meters

# Wait after a failed reload before trying again (seconds)
RELOAD_RETRY_DELAY = 300

# Earlier than any monthly data
MONTHLY_START = date(1700, 1, 1)


# Meteostat before 2.5 has nearest neighbor and lapse rate thresholds as
# settings, with other defaults: set them to interpolate like later versions
# (no nearest neighbor, lapse rate whenever the point has an elevation)
_LEGACY_INTERPOLATION = (
    {"distance_threshold": 0, "elevation_threshold": 50, "lapse_rate_threshold": 0}
    if isinstance(
        inspect.signature(ms.interpolate).parameters["distance_threshold"].default,
        int,
    )
    else {}
)


def configure_user_agent(version: str) -> None:
    """
    Identify the Meteostat API in the library's requests

    Sets ``ms.config.user_agent`` to ``meteostat-api/<version>``, unless
    ``MS_USER_AGENT`` is set.
    """
    if os.environ.get("MS_USER_AGENT"):
        return
    ms.config.user_agent = f"meteostat-api/{version}"


def normalize(text: str) -> str:
    """
    Normalize text for searching: case and accent insensitive
    """
    decomposed = unicodedata.normalize("NFKD", text)
    stripped = "".join(c for c in decomposed if not unicodedata.combining(c))
    return " ".join(stripped.casefold().split())


def _value(value: Any) -> Any:
    """
    Convert missing values to None and NumPy scalars to Python types
    """
    if value is None or (not isinstance(value, (list, dict)) and pd.isna(value)):
        return None
    return value.item() if hasattr(value, "item") else value


def _distance(
    latitude: float, longitude: float, lats: np.ndarray, lons: np.ndarray
) -> np.ndarray:
    """
    Haversine distance in meters
    """
    lat1, lon1 = np.radians(latitude), np.radians(longitude)
    lat2, lon2 = np.radians(lats), np.radians(lons)
    a = (
        np.sin((lat2 - lat1) / 2) ** 2
        + np.cos(lat1) * np.cos(lat2) * np.sin((lon2 - lon1) / 2) ** 2
    )
    return 2 * EARTH_RADIUS * np.arcsin(np.sqrt(np.clip(a, 0, 1)))


class _StationIndex:
    """
    The stations DataFrame, prepared for lookups and searches
    """

    def __init__(self, df: pd.DataFrame) -> None:
        df = df.sort_index()
        df.index = df.index.astype(str)
        self.df = df
        self.name_columns = [
            c for c in df.columns if c == "name" or c.startswith("names_")
        ]
        self.identifier_columns = [
            c for c in df.columns if c.startswith("identifiers_")
        ]
        self.ids = df.index.to_numpy()
        self.country = self._upper("country")
        self.region = self._upper("region")
        self.wmo = self._upper("identifiers_wmo")
        self.icao = self._upper("identifiers_icao")
        self.latitude = df["latitude"].to_numpy(dtype="float64")
        self.longitude = df["longitude"].to_numpy(dtype="float64")
        names = df[self.name_columns].astype("string").fillna("")
        self.search = (
            names.apply(lambda row: "\n".join(v for v in row if v), axis=1)
            .map(normalize)
            .to_numpy()
            if len(df)
            else np.array([], dtype=object)
        )

    def _upper(self, column: str) -> np.ndarray:
        if column not in self.df.columns:
            return np.full(len(self.df), "", dtype=object)
        return self.df[column].astype("string").fillna("").str.upper().to_numpy()

    def record(self, position: int, distance: float | None = None) -> StationRecord:
        """
        Convert a row to a StationRecord
        """
        row = self.df.iloc[position]
        name = _value(row.get("name"))
        names = {
            column.removeprefix("names_"): str(value)
            for column in self.name_columns
            if column.startswith("names_")
            and column != "names_en"
            and (value := _value(row[column]))
        }
        identifiers = {
            column.removeprefix("identifiers_"): str(value)
            for column in self.identifier_columns
            if (value := _value(row[column])) is not None
        }
        elevation = _value(row.get("elevation"))
        return StationRecord(
            id=str(self.ids[position]),
            name=name,
            names=names,
            country=_value(row.get("country")),
            region=_value(row.get("region")),
            latitude=_value(row.get("latitude")),
            longitude=_value(row.get("longitude")),
            elevation=int(elevation) if elevation is not None else None,
            timezone=_value(row.get("timezone")),
            identifiers=identifiers,
            distance=round(distance) if distance is not None else None,
        )

    def position(self, station_id: str) -> int | None:
        position = self.df.index.searchsorted(station_id)
        if position < len(self.ids) and self.ids[position] == station_id:
            return int(position)
        return None

    def query(self, query: StationQuery) -> StationPage:
        mask = np.ones(len(self.ids), dtype=bool)
        if query.country:
            mask &= self.country == query.country.strip().upper()
        if query.region:
            region = query.region.strip().upper()
            if "-" in region:
                country, region = region.split("-", 1)
                mask &= self.country == country
            mask &= self.region == region
        if query.wmo:
            mask &= self.wmo == query.wmo.strip().upper()
        if query.icao:
            mask &= self.icao == query.icao.strip().upper()
        if query.q and (q := normalize(query.q)):
            upper = q.upper()
            mask &= (
                np.array([q in text for text in self.search], dtype=bool)
                | (self.wmo == upper)
                | (self.icao == upper)
                # Meteostat IDs are case-sensitive, as in get()
                | (self.ids == query.q.strip())
            )

        positions = np.flatnonzero(mask)
        distances = None
        if query.latitude is not None and query.longitude is not None:
            distances = _distance(
                query.latitude,
                query.longitude,
                self.latitude[positions],
                self.longitude[positions],
            )
            valid = ~np.isnan(distances)
            if query.radius is not None:
                valid &= distances <= query.radius
            positions, distances = positions[valid], distances[valid]
            order = np.lexsort((self.ids[positions], distances))
            positions, distances = positions[order], distances[order]

        total = len(positions)
        stop = query.offset + query.limit if query.limit is not None else None
        page = slice(query.offset, stop)
        items = [
            self.record(int(p), float(distances[i]) if distances is not None else None)
            for i, p in zip(range(total)[page], positions[page])
        ]
        return StationPage(total=total, items=items)


class LibraryStationSource:
    """
    Station meta data and inventories from the library's Parquet files

    Keeps both DataFrames in memory and reloads them in the background when
    the library's TTLs (``MS_STATIONS_PARQUET_TTL``,
    ``MS_INVENTORY_PARQUET_TTL``) expire, serving the previous data until
    then. After a failed reload, it waits ``retry_delay`` seconds before
    trying again. The first load of each DataFrame runs once: concurrent
    callers wait for it.
    """

    def __init__(
        self,
        stations: Callable[[], pd.DataFrame] | None = None,
        inventory: Callable[[], pd.DataFrame] | None = None,
        stations_ttl: int | None = None,
        inventory_ttl: int | None = None,
        clock: Callable[[], float] = time.monotonic,
        retry_delay: float = RELOAD_RETRY_DELAY,
    ) -> None:
        self._load_stations = stations or ms.stations
        self._load_inventory = inventory or (lambda: ms.inventory().df)
        self._stations_ttl = stations_ttl
        self._inventory_ttl = inventory_ttl
        self._clock = clock
        self._retry_delay = retry_delay
        self._lock = threading.Lock()
        # Serialize the first load of each DataFrame
        self._first_load = {
            "stations": threading.Lock(),
            "inventory": threading.Lock(),
        }
        self._index: _StationIndex | None = None
        self._inventory: pd.DataFrame | None = None
        self._loaded_at: dict[str, float] = {}
        self._reloading: set[str] = set()
        self._failed_at: dict[str, float] = {}

    def _ttl(self, name: str) -> int:
        if name == "stations":
            ttl = self._stations_ttl
            return ttl if ttl is not None else ms.config.stations_parquet_ttl
        ttl = self._inventory_ttl
        return ttl if ttl is not None else ms.config.inventory_parquet_ttl

    def _read(self, name: str) -> None:
        if name == "stations":
            index = _StationIndex(self._load_stations())
            with self._lock:
                self._index = index
        else:
            df = self._load_inventory()
            if df is not None and not df.empty:
                df = df.sort_index()
            with self._lock:
                self._inventory = df
        with self._lock:
            self._loaded_at[name] = self._clock()
            self._failed_at.pop(name, None)

    def _read_once(self, name: str) -> None:
        """
        Load data unless it's loaded, waiting for a load in progress
        """
        with self._first_load[name]:
            if name not in self._loaded_at:
                self._read(name)

    def _reload(self, name: str) -> None:
        try:
            self._read(name)
            logger.info("Reloaded %s", name)
        except Exception:
            logger.exception(
                "Failed to reload %s, retrying in %s s", name, self._retry_delay
            )
            with self._lock:
                self._failed_at[name] = self._clock()
        finally:
            with self._lock:
                self._reloading.discard(name)

    def _ensure(self, name: str) -> None:
        """
        Load data on first use, and reload it in the background once expired
        """
        loaded = self._loaded_at.get(name)
        if loaded is None:
            self._read_once(name)
            return
        now = self._clock()
        if now - loaded <= self._ttl(name):
            return
        with self._lock:
            if name in self._reloading:
                return
            failed = self._failed_at.get(name)
            if failed is not None and now - failed < self._retry_delay:
                return
            self._reloading.add(name)
        threading.Thread(target=self._reload, args=(name,), daemon=True).start()

    def load(self) -> None:
        """
        Load stations and inventory (at startup)
        """
        self._read_once("stations")
        self._read_once("inventory")

    @property
    def _stations(self) -> _StationIndex:
        self._ensure("stations")
        assert self._index is not None
        return self._index

    def get(self, station_id: str) -> StationRecord | None:
        index = self._stations
        position = index.position(station_id.strip())
        return index.record(position) if position is not None else None

    def search(self, query: StationQuery) -> StationPage:
        return self._stations.query(query)

    def nearby(
        self, latitude: float, longitude: float, radius: int, limit: int | None = None
    ) -> list[StationRecord]:
        query = StationQuery(
            latitude=latitude, longitude=longitude, radius=radius, limit=limit
        )
        return self._stations.query(query).items

    def inventory(self, station_id: str) -> list[InventoryRecord]:
        self._ensure("inventory")
        df = self._inventory
        if df is None or df.empty:
            return []
        try:
            rows = df.xs(station_id, level="station")
        except KeyError:
            return []
        records = []
        for (provider, parameter), row in rows.sort_index().iterrows():
            start, end = row.get("start"), row.get("end")
            completeness = _value(row.get("completeness"))
            records.append(
                InventoryRecord(
                    provider=str(provider),
                    parameter=str(parameter),
                    start=pd.Timestamp(start).date() if _value(start) else None,
                    end=pd.Timestamp(end).date() if _value(end) else None,
                    completeness=int(completeness)
                    if completeness is not None
                    else None,
                )
            )
        return records


def _utc(value: datetime) -> datetime:
    return value.astimezone(UTC)


def _utc_index(df: pd.DataFrame | None) -> pd.DataFrame | None:
    """
    Make an hourly DataFrame's time index UTC-aware
    """
    if df is None or df.empty:
        return None
    index = pd.DatetimeIndex(df.index)
    df.index = (
        index.tz_localize("UTC") if index.tz is None else index.tz_convert("UTC")
    ).rename("time")
    return df


def _months(start: int, end: int) -> int:
    return (end - start + 1) * 12


def _completeness(df: pd.DataFrame | None, parameters: list[str], months: int) -> int:
    """
    Share of available monthly values in percent
    """
    if df is None or df.empty or months <= 0:
        return 0
    shares = [
        min(df[p].notna().sum() / months, 1.0) if p in df.columns else 0.0
        for p in parameters
    ]
    return round(100 * sum(shares) / len(shares)) if shares else 0


def _stations_with_data(ts: ms.TimeSeries) -> set[str]:
    """
    IDs of the stations which have at least one value in a time series
    """
    if ts.empty:
        return set()
    df = ts.fetch()
    if df is None or df.empty:
        return set()
    rows = df.notna().any(axis=1)
    if "station" not in (df.index.names or []):
        return set(ts.stations.index) if bool(rows.any()) else set()
    return set(rows[rows].index.get_level_values("station"))


def _nearest_with_data(
    point: PointRequest, series: Callable[[list[str]], ms.TimeSeries]
) -> tuple[list[str], ms.TimeSeries | None]:
    """
    The nearest ``point.limit`` candidate stations whose time series isn't
    empty, checked in order of distance. Each library call loads as many
    stations as are still missing, so no more stations are loaded than needed.

    Also returns the time series of these stations if the first call
    provided all of them (the usual case), so it can be interpolated without
    loading the data again.
    """
    used: list[str] = []
    reusable: ms.TimeSeries | None = None
    offset = 0
    while len(used) < point.limit and offset < len(point.stations):
        batch = point.stations[offset : offset + point.limit - len(used)]
        ts = series(batch)
        with_data = _stations_with_data(ts)
        found = [s for s in batch if s in with_data]
        if offset == 0 and found == batch:
            reusable = ts
        used += found
        offset += len(batch)
    return used, reusable


class LibraryTimeSeriesSource:
    """
    Time series through ``ms.hourly()``, ``ms.daily()``, ``ms.monthly()``,
    ``ms.annual()``, ``ms.normals()`` and ``ms.interpolate()``
    """

    def _timeseries(self, target: Any, request: TimeSeriesRequest) -> ms.TimeSeries:
        parameters = [ms.Parameter(p) for p in request.parameters]
        granularity = request.granularity
        if granularity == "hourly":
            assert isinstance(request.start, datetime)
            assert isinstance(request.end, datetime)
            return ms.hourly(
                target,
                _utc(request.start),
                _utc(request.end),
                timezone="UTC",
                parameters=parameters,
                model=request.model,
            )
        if granularity == "daily":
            return ms.daily(
                target,
                request.start,  # type: ignore[arg-type]
                request.end,  # type: ignore[arg-type]
                parameters=parameters,
                model=request.model,
            )
        if granularity == "monthly":
            start, end = request.start, request.end
            # The library only limits the period if both start and end are
            # given, so an open end is the end of the current month and an
            # open start the beginning of the data
            if start is not None and end is None:
                end = date.today().replace(day=28) + timedelta(days=4)
            if end is not None and start is None:
                start = MONTHLY_START
            return ms.monthly(
                target,
                start,  # type: ignore[arg-type]
                end,  # type: ignore[arg-type]
                parameters=parameters,
                model=request.model,
            )
        if granularity == "annual":
            start, end = request.start, request.end
            return ms.annual(
                target,
                start.year if isinstance(start, date) else None,
                end.year if isinstance(end, date) else None,
                parameters=parameters,
                model=request.model,
            )
        raise ValueError(f"Unsupported granularity '{granularity}'")

    @staticmethod
    def _period(request: TimeSeriesRequest) -> tuple[int, int]:
        start, end = request.start, request.end
        assert isinstance(start, int) and isinstance(end, int)
        return start, end

    def _normals_series(self, target: Any, request: TimeSeriesRequest) -> ms.TimeSeries:
        start, end = self._period(request)
        parameters = [ms.Parameter(p) for p in request.parameters]
        return ms.normals(
            target, start, end, parameters=parameters, model=request.model
        )

    def _normals_monthly(
        self, target: Any, request: TimeSeriesRequest
    ) -> ms.TimeSeries:
        """
        The monthly data of the normals period (for the completeness)
        """
        start, end = self._period(request)
        return ms.monthly(
            target,
            date(start, 1, 1),
            date(end, 12, 31),
            parameters=[ms.Parameter(p) for p in request.parameters],
            model=request.model,
        )

    def _normals(self, target: Any, request: TimeSeriesRequest) -> tuple:
        return (
            self._normals_series(target, request),
            self._normals_monthly(target, request),
            self._period(request),
        )

    def station(self, station_id: str, request: TimeSeriesRequest) -> TimeSeriesData:
        if request.granularity == "normals":
            normals, monthly, period = self._normals(station_id, request)
            return TimeSeriesData(
                df=normals.fetch(sources=True),
                completeness=_completeness(
                    monthly.fetch(), request.parameters, _months(*period)
                ),
            )
        df = self._timeseries(station_id, request).fetch(sources=True)
        if request.granularity == "hourly":
            df = _utc_index(df)
        return TimeSeriesData(df=df)

    def point(self, point: PointRequest, request: TimeSeriesRequest) -> TimeSeriesData:
        location = ms.Point(point.latitude, point.longitude, point.elevation)
        settings = asdict(point.interpolation) if point.interpolation else {}
        if settings:
            settings.update(_LEGACY_INTERPOLATION)

        def interpolate(ts: ms.TimeSeries) -> ms.TimeSeries:
            return ms.interpolate(ts, location, **settings)

        if request.granularity == "normals":
            stations, normals = _nearest_with_data(
                point, lambda batch: self._normals_series(batch, request)
            )
            if not stations:
                return TimeSeriesData(df=None, completeness=0, stations=[])
            if normals is None:
                normals = self._normals_series(stations, request)
            monthly = self._normals_monthly(stations, request)
            return TimeSeriesData(
                df=interpolate(normals).fetch(sources=True),
                completeness=_completeness(
                    interpolate(monthly).fetch(),
                    request.parameters,
                    _months(*self._period(request)),
                ),
                stations=stations,
            )
        stations, ts = _nearest_with_data(
            point, lambda batch: self._timeseries(batch, request)
        )
        if not stations:
            return TimeSeriesData(df=None, stations=[])
        if ts is None:
            ts = self._timeseries(stations, request)
        df = interpolate(ts).fetch(sources=True)
        if request.granularity == "hourly":
            df = _utc_index(df)
        return TimeSeriesData(df=df, stations=stations)
