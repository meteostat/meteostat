"""
Default data sources based on the Meteostat Python library

Per-request options are passed as per-call arguments (e.g. ``model=``),
never through the library's global configuration.
"""

import logging
import os
import threading
import time
import unicodedata
from collections.abc import Callable
from dataclasses import asdict, dataclass, replace
from datetime import UTC, date, datetime
from typing import Any

import meteostat as ms
import numpy as np
import pandas as pd
from meteostat.api.monthly import DEFAULT_PARAMETERS as NORMALS_DEFAULTS
from meteostat.core.normals import find_latest

from meteostat_api.sources.base import (
    InventoryRecord,
    PointRequest,
    StationPage,
    StationQuery,
    StationRecord,
    TimeSeriesData,
    TimeSeriesRequest,
    TrendsData,
)
from meteostat_api.sources.reference import find_reference_station

logger = logging.getLogger("meteostat_api")

EARTH_RADIUS = 6371000  # Mean earth radius in meters

# Wait after a failed reload before trying again (seconds)
RELOAD_RETRY_DELAY = 300

# The dew point isn't part of the library's data, but calculated
DEW_POINT = "dwpt"
DEW_POINT_PARAMETERS = ("temp", "rhum")

# Parameters which can be compared with climate normals
NORMALS_PARAMETERS = [
    p for p in NORMALS_DEFAULTS if p not in (ms.Parameter.TXMN, ms.Parameter.TXMX)
]

# Returns the time series of one or more stations, None if not available
Fetch = Callable[[Any], ms.TimeSeries | None]


@dataclass(frozen=True)
class _Loaded:
    """
    A time series of a station or point, and the stations it's based on
    """

    ts: ms.TimeSeries
    stations: list[str]


class _Station:
    """
    Loads the data of a station
    """

    def __init__(self, station_id: str) -> None:
        self.id = station_id

    def load(self, fetch: Fetch) -> _Loaded | None:
        ts = fetch(self.id)
        return _Loaded(ts, [self.id]) if ts is not None else None


class _Point:
    """
    Interpolates the data of a point
    """

    def __init__(self, point: PointRequest) -> None:
        self.candidates = point.stations
        self.limit = point.limit
        self.location = ms.Point(point.latitude, point.longitude, point.elevation)
        self.settings = asdict(point.interpolation) if point.interpolation else {}

    def load(self, fetch: Fetch) -> _Loaded | None:
        """
        Data of the nearest stations which have any
        """
        return self._interpolate(ms.nearest(fetch, self.candidates, limit=self.limit))

    def load_from(self, stations: list[str], fetch: Fetch) -> _Loaded | None:
        """
        Data of certain stations
        """
        return self._interpolate(fetch(stations))

    def _interpolate(self, ts: ms.TimeSeries | None) -> _Loaded | None:
        if ts is None or ts.empty:
            return None
        return _Loaded(
            ms.interpolate(ts, self.location, **self.settings),
            [str(station) for station in ts.stations.index],
        )


Target = _Station | _Point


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


def _parameters(request: TimeSeriesRequest) -> list[ms.Parameter]:
    """
    The parameters to load: the dew point is calculated from temperature and
    relative humidity
    """
    names = [p for p in request.parameters if p != DEW_POINT]
    if DEW_POINT in request.parameters:
        names += [p for p in DEW_POINT_PARAMETERS if p not in names]
    return [ms.Parameter(p) for p in names]


def _add_dew_point(df: pd.DataFrame | None) -> None:
    if df is None or not set(DEW_POINT_PARAMETERS) <= set(df.columns):
        return
    df[DEW_POINT] = ms.dew_point(df["temp"], df["rhum"]).round(1)
    df[f"{DEW_POINT}_source"] = [
        # Each provider once
        " ".join(dict.fromkeys(f"{temp} {rhum}".split())) if known else None
        for temp, rhum, known in zip(
            df["temp_source"], df["rhum_source"], df[DEW_POINT].notna()
        )
    ]


def _period(ts: ms.TimeSeries) -> tuple[int, int]:
    """
    The reference period of climate normals
    """
    assert ts.start is not None and ts.end is not None
    return ts.start.year, ts.end.year


class LibraryTimeSeriesSource:
    """
    Time series through ``ms.hourly()``, ``ms.daily()``, ``ms.monthly()``,
    ``ms.annual()`` and ``ms.normals()``, for points interpolated from the
    nearest stations with data (``ms.nearest()``, ``ms.interpolate()``)
    """

    def station(self, station_id: str, request: TimeSeriesRequest) -> TimeSeriesData:
        return self._data(_Station(station_id), request)

    def point(self, point: PointRequest, request: TimeSeriesRequest) -> TimeSeriesData:
        data = self._data(_Point(point), request)
        return replace(data, stations=data.stations or [])

    def _data(self, target: Target, request: TimeSeriesRequest) -> TimeSeriesData:
        if request.granularity == "normals":
            return self._normals_data(target, request)

        loaded = target.load(lambda stations: self._series(stations, request))
        if loaded is None:
            return TimeSeriesData(df=None)
        df = loaded.ts.fetch(sources=True)
        period = None
        if df is not None and request.normals:
            period = self._compare(df, loaded, target, request)
        if request.granularity == "hourly":
            _add_dew_point(df)
            df = _utc_index(df)
        return TimeSeriesData(
            df=df, stations=self._stations(target, loaded), normals_period=period
        )

    @staticmethod
    def _stations(target: Target, loaded: _Loaded) -> list[str] | None:
        """
        The stations which a point's data is interpolated from
        """
        return loaded.stations if isinstance(target, _Point) else None

    @staticmethod
    def _series(target: Any, request: TimeSeriesRequest) -> ms.TimeSeries:
        start: Any = request.start
        end: Any = request.end
        options: dict[str, Any] = {
            "parameters": _parameters(request),
            "model": request.model,
        }
        if request.granularity == "hourly":
            return ms.hourly(target, _utc(start), _utc(end), timezone="UTC", **options)
        if request.granularity == "daily":
            return ms.daily(target, start, end, **options)
        if request.granularity == "monthly":
            return ms.monthly(target, start, end, **options)
        if request.granularity == "annual":
            return ms.annual(
                target,
                start.year if start else None,
                end.year if end else None,
                **options,
            )
        raise ValueError(f"Unsupported granularity '{request.granularity}'")

    @staticmethod
    def _normals(
        target: Target,
        parameters: list[ms.Parameter],
        model: bool,
        period: tuple[int, int] | None = None,
        available: Callable[[list[str]], list[str]] | None = None,
    ) -> _Loaded | None:
        """
        Climate normals of a period, or of the latest one with enough data

        ``available`` reduces the stations which have normals to those which are
        an option.
        """
        loaded: list[_Loaded] = []

        def fetch(start: int, end: int) -> ms.TimeSeries | None:
            def normals(stations: Any) -> ms.TimeSeries:
                return ms.normals(
                    stations, start, end, parameters=parameters, model=model
                )

            def limited(stations: list[str]) -> ms.TimeSeries | None:
                # Most stations have no normals: don't check the others first
                ts = ms.nearest(normals, stations, limit=len(stations))
                if ts is None or available is None:
                    return ts
                found = [str(station) for station in ts.stations.index]
                suitable = available(found)
                if suitable == found:
                    return ts
                return normals(suitable) if suitable else None

            result = target.load(normals if available is None else limited)
            if result is None:
                return None
            loaded.append(result)
            return result.ts

        ts = fetch(*period) if period else find_latest(fetch, parameters)
        return next((result for result in loaded if result.ts is ts), None)

    def _normals_data(
        self, target: Target, request: TimeSeriesRequest
    ) -> TimeSeriesData:
        parameters = _parameters(request)
        requested = None
        if isinstance(request.start, int) and isinstance(request.end, int):
            requested = (request.start, request.end)
        normals = self._normals(target, parameters, request.model, requested)
        if normals is None:
            return TimeSeriesData(df=None, completeness=0)

        start, end = period = requested or _period(normals.ts)

        def monthly(stations: Any) -> ms.TimeSeries:
            return ms.monthly(
                stations,
                date(start, 1, 1),
                date(end, 12, 31),
                parameters=parameters,
                model=request.model,
            )

        # Of the same stations
        months = (
            target.load_from(normals.stations, monthly)
            if isinstance(target, _Point)
            else target.load(monthly)
        )
        completeness = months.ts.completeness() if months is not None else None
        return TimeSeriesData(
            df=normals.ts.fetch(sources=True),
            completeness=round(100 * min(completeness or 0, 1)),
            stations=self._stations(target, normals),
            normals_period=period,
            climate=ms.koppen(normals.ts),
        )

    def _compare(
        self,
        df: pd.DataFrame,
        loaded: _Loaded,
        target: Target,
        request: TimeSeriesRequest,
    ) -> tuple[int, int] | None:
        """
        Add the latest climate normals and the differences from them, and
        return their period
        """
        parameters: list[ms.Parameter] = [
            p for p in NORMALS_PARAMETERS if p in request.parameters
        ]
        if not parameters:
            return None

        selected = replace(request, parameters=[str(p) for p in parameters])

        def series(stations: Any) -> ms.TimeSeries:
            return self._series(stations, selected)

        reference = None
        if isinstance(target, _Point):
            # Only stations which have both normals and data can tell what's
            # normal in comparison with this data
            normals = self._normals(
                target, parameters, request.model, available=_with_data(series)
            )
            if normals is not None and set(normals.stations) != set(loaded.stations):
                reference = target.load_from(normals.stations, series)
        else:
            normals = self._normals(target, parameters, request.model)
        if normals is None:
            return None

        compared = ms.anomalies(
            loaded.ts, normals.ts, reference.ts if reference is not None else None
        )
        climate = normals.ts.fetch(sources=True)
        assert compared is not None and climate is not None
        for parameter in parameters:
            if f"{parameter}_normal" not in compared.columns:
                continue
            for column in (f"{parameter}_normal", f"{parameter}_anomaly"):
                df[column] = compared[column]
            sources = climate[f"{parameter}_source"].dropna()
            df[f"{parameter}_normal_source"] = " ".join(
                dict.fromkeys(" ".join(sources).split())
            )
        return _period(normals.ts)


def _with_data(series: Fetch) -> Callable[[list[str]], list[str]]:
    """
    Reduces a list of stations to those with data
    """
    known: dict[str, bool] = {}

    def available(stations: list[str]) -> list[str]:
        unknown = [station for station in stations if station not in known]
        if unknown:
            ts = ms.nearest(series, unknown, limit=len(unknown))
            found = set(ts.stations.index) if ts is not None else set()
            known.update({station: station in found for station in unknown})
        return [station for station in stations if known[station]]

    return available


class LibraryClimateSource:
    """
    Trends through ``ms.trend()``, and stations with long records
    """

    def trends(self, station_id: str, request: TimeSeriesRequest) -> TrendsData:
        ts = LibraryTimeSeriesSource._series(station_id, request)
        trends = {
            p: trend
            for p in request.parameters
            if (trend := ms.trend(ts, p)) is not None
        }
        return TrendsData(trends, ts.fetch(sources=True) if trends else None)

    def reference_station(
        self,
        latitude: float,
        longitude: float,
        elevation: int | None,
        radius: int,
        exclude: str | None = None,
    ) -> str | None:
        return find_reference_station(
            ms.Point(latitude, longitude, elevation), radius=radius, exclude=exclude
        )
