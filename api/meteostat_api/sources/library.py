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
from meteostat.core.aggregation import AGGREGATIONS
from meteostat.core.normals import PERIODS, find_latest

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

# Most stations per request to the library, see ms.config.block_large_requests
BATCH_SIZE = 10

# Climate normals of a parameter are complete if they cover the whole year
MONTHS = 12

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

    def load_each(self, fetches: list[Fetch]) -> _Loaded | None:
        """
        Data of the nearest stations which have any, selected separately for
        each of ``fetches``
        """
        return self.combine(
            [ms.nearest(fetch, self.candidates, limit=self.limit) for fetch in fetches]
        )

    def combine(self, series: list[ms.TimeSeries | None]) -> _Loaded | None:
        """
        Interpolates several time series together, e.g. of different parameters
        """
        found = [ts for ts in series if ts is not None and not ts.empty]
        return self._interpolate(ms.merge(found)) if found else None

    def _interpolate(self, ts: ms.TimeSeries | None) -> _Loaded | None:
        if ts is None or ts.empty:
            return None
        stations = {str(station) for station in ts.stations.index}
        return _Loaded(
            ms.interpolate(ts, self.location, **self.settings),
            # Closest first
            [station for station in self.candidates if station in stations],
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

        loaded = self._load(target, request)
        if loaded is None:
            return TimeSeriesData(df=None)
        df = loaded.ts.fetch(sources=True)
        climate = None
        if df is not None and request.anomalies:
            climate = self._compare(df, loaded, target, request)
        if request.granularity == "hourly":
            _add_dew_point(df)
            df = _utc_index(df)
        return TimeSeriesData(
            df=df,
            stations=self._stations(target, loaded),
            normals_period=climate[0] if climate else None,
            normals=climate[1] if climate else None,
        )

    def _load(self, target: Target, request: TimeSeriesRequest) -> _Loaded | None:
        def series(stations: Any) -> ms.TimeSeries:
            return self._series(stations, request)

        if not isinstance(target, _Point) or DEW_POINT not in request.parameters:
            return target.load(series)

        # Stations without the humidity must not take the place of those which
        # the dew point can be calculated from
        dew_point = replace(request, parameters=[DEW_POINT])
        fetches = [_with_dew_point(lambda stations: self._series(stations, dew_point))]
        others = [p for p in request.parameters if p != DEW_POINT]
        if others:
            rest = replace(request, parameters=others)
            fetches.append(lambda stations: self._series(stations, rest))
        return target.load_each(fetches)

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
    ) -> _Loaded | None:
        """
        Climate normals of a period, or of the latest one with enough data
        """

        def load(start: int, end: int) -> _Loaded | None:
            return target.load(
                lambda stations: ms.normals(
                    stations, start, end, parameters=parameters, model=model
                )
            )

        return load(*period) if period else _find_latest(load, parameters)

    def _normals_data(
        self, target: Target, request: TimeSeriesRequest
    ) -> TimeSeriesData:
        parameters = _parameters(request)
        requested = None
        if isinstance(request.start, int) and isinstance(request.end, int):
            requested = (request.start, request.end)
        normals = self._normals(target, parameters, request.model, requested)
        # Without normals, the completeness is that of the default period
        start, end = period = requested or (
            _period(normals.ts) if normals is not None else PERIODS[0]
        )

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
            if isinstance(target, _Point) and normals is not None
            else target.load(monthly)
        )
        ratio = months.ts.completeness() if months is not None else None
        completeness = round(100 * min(ratio or 0, 1))
        if normals is None:
            return TimeSeriesData(df=None, completeness=completeness)
        return TimeSeriesData(
            df=normals.ts.fetch(sources=True),
            completeness=completeness,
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
    ) -> tuple[tuple[int, int], pd.DataFrame] | None:
        """
        Add the differences from the latest climate normals, and return their
        period and the normals
        """
        parameters: list[ms.Parameter] = [
            p for p in NORMALS_PARAMETERS if p in request.parameters
        ]
        if not parameters:
            return None

        reference = None
        if isinstance(target, _Point):
            normals, reference = self._point_normals(
                target, loaded, parameters, request
            )
        else:
            normals = self._normals(target, parameters, request.model)
        if normals is None:
            return None

        compared = ms.anomalies(
            loaded.ts, normals.ts, reference.ts if reference is not None else None
        )
        climate = normals.ts.fetch(sources=True)
        assert compared is not None and climate is not None
        if "station" in climate.index.names:
            climate = climate.droplevel("station")
        climate = climate.reindex(range(1, 13))
        if reference is not None:
            _adjust(climate, compared, ms.anomalies(loaded.ts, normals.ts))
        columns = []
        for parameter in parameters:
            if f"{parameter}_anomaly" not in compared.columns:
                continue
            df[f"{parameter}_anomaly"] = compared[f"{parameter}_anomaly"]
            columns += [parameter, f"{parameter}_source"]
        return _period(normals.ts), climate[columns]

    def _point_normals(
        self,
        point: _Point,
        loaded: _Loaded,
        parameters: list[ms.Parameter],
        request: TimeSeriesRequest,
    ) -> tuple[_Loaded | None, _Loaded | None]:
        """
        The latest climate normals to compare a point's data with, and the data
        of the stations they come from if these aren't the ones of the data

        Only stations which have both normals and data of a parameter can tell
        what's normal in comparison with this data. That's why the stations are
        selected separately for each parameter.
        """

        def series(stations: list[str], names: list[ms.Parameter]) -> ms.TimeSeries:
            selected = replace(request, parameters=[str(p) for p in names])
            return self._series(stations, selected)

        available = _Available(lambda stations: series(stations, parameters))
        selections: list[tuple[_Loaded, dict[ms.Parameter, list[str]]]] = []

        def load(start: int, end: int) -> _Loaded | None:
            def normals(stations: list[str], names: list[ms.Parameter]) -> Any:
                return ms.normals(
                    stations, start, end, parameters=names, model=request.model
                )

            selection = _select(point, parameters, normals, available)
            result = point.combine(_by_stations(selection, normals))
            if result is not None:
                selections.append((result, selection))
            return result

        found = _find_latest(load, parameters)
        if found is None:
            return None, None
        selection = next(chosen for result, chosen in selections if result is found)
        of_data = available(loaded.stations)
        if all(
            set(stations) == {s for s in loaded.stations if parameter in of_data[s]}
            for parameter, stations in selection.items()
        ):
            return found, None
        return found, point.combine(_by_stations(selection, series))


def _adjust(
    climate: pd.DataFrame, compared: pd.DataFrame, original: pd.DataFrame | None
) -> None:
    """
    Applies the adjustment of the normals in ``compared`` to the monthly
    climate normals, so that both are consistent

    ``original`` is the same comparison without an adjustment. In
    ``ms.anomalies()``, it's one ratio (totals) or difference for all rows.
    """
    assert original is not None
    for parameter in climate.columns:
        column = f"{parameter}_normal"
        if column not in compared.columns:
            continue
        adjusted, before = compared[column], original[column]
        known = adjusted.notna() & before.notna()
        if not known.any():
            # Nothing tells what's normal in comparison with this data
            climate[parameter] = None
            continue
        values = climate[parameter].astype("float64")
        if AGGREGATIONS.get(parameter) == "sum":
            total = before[known].sum()
            values *= adjusted[known].sum() / total if total else 1
        else:
            values += (adjusted[known] - before[known]).mean()
        climate[parameter] = values.round(1)


def _find_latest(
    load: Callable[[int, int], _Loaded | None], parameters: list[ms.Parameter]
) -> _Loaded | None:
    """
    ``find_latest()``, but with the stations of the climate normals
    """
    results: list[_Loaded] = []

    def fetch(start: int, end: int) -> ms.TimeSeries | None:
        result = load(start, end)
        if result is None:
            return None
        results.append(result)
        return result.ts

    ts = find_latest(fetch, parameters)
    return next((result for result in results if result.ts is ts), None)


def _values(ts: ms.TimeSeries | None) -> pd.DataFrame | None:
    """
    Which values of several stations there are
    """
    df = ts.fetch() if ts is not None else None
    return df.notna() if df is not None and not df.empty else None


class _Available:
    """
    The parameters which stations have data for, each station is loaded once
    """

    def __init__(self, fetch: Fetch) -> None:
        self.fetch = fetch
        self.known: dict[str, set[str]] = {}

    def __call__(self, stations: list[str]) -> dict[str, set[str]]:
        unknown = [station for station in stations if station not in self.known]
        # The library limits the number of stations per request
        for offset in range(0, len(unknown), BATCH_SIZE):
            batch = unknown[offset : offset + BATCH_SIZE]
            self.known.update({station: set() for station in batch})
            values = _values(self.fetch(batch))
            if values is None:
                continue
            for station, row in values.groupby(level="station").any().iterrows():
                self.known[str(station)] = {str(p) for p in row.index[row]}
        return {station: self.known[station] for station in stations}


def _select(
    point: _Point,
    parameters: list[ms.Parameter],
    normals: Callable[[list[str], list[ms.Parameter]], ms.TimeSeries | None],
    available: _Available,
) -> dict[ms.Parameter, list[str]]:
    """
    The nearest stations with both climate normals and data, for each parameter

    Like in ``ms.nearest()``, normals which don't cover all months only count
    if no station has complete ones.
    """
    complete: dict[ms.Parameter, list[str]] = {p: [] for p in parameters}
    partial: dict[ms.Parameter, list[str]] = {p: [] for p in parameters}

    for offset in range(0, len(point.candidates), point.limit):
        missing = [p for p in parameters if len(complete[p]) < point.limit]
        if not missing:
            break
        batch = point.candidates[offset : offset + point.limit]
        values = _values(normals(batch, missing))
        if values is None:
            continue
        months = values.groupby(level="station").sum()
        # Most stations have no normals: don't check the data of the others
        stations = [s for s in batch if s in months.index and months.loc[s].any()]
        of_data = available(stations)
        for parameter in missing:
            if parameter not in months.columns:
                continue
            for station in stations:
                count = months.loc[station, parameter]
                if count and parameter in of_data[station]:
                    group = complete if count >= MONTHS else partial
                    group[parameter].append(station)

    selection = {p: (complete[p] or partial[p])[: point.limit] for p in parameters}
    return {p: stations for p, stations in selection.items() if stations}


def _by_stations(
    selection: dict[ms.Parameter, list[str]],
    fetch: Callable[[list[str], list[ms.Parameter]], ms.TimeSeries | None],
) -> list[ms.TimeSeries | None]:
    """
    Loads each parameter from its stations, those with the same ones together
    """
    groups: dict[tuple[str, ...], list[ms.Parameter]] = {}
    for parameter, stations in selection.items():
        groups.setdefault(tuple(stations), []).append(parameter)
    return [fetch(list(stations), names) for stations, names in groups.items()]


def _with_dew_point(fetch: Fetch) -> Fetch:
    """
    Leaves out stations which never have all values that the dew point is
    calculated from at the same time
    """

    def complete(stations: list[str]) -> ms.TimeSeries | None:
        ts = fetch(stations)
        values = _values(ts)
        if values is None:
            return None
        values = values.reindex(columns=list(DEW_POINT_PARAMETERS), fill_value=False)
        found = values.all(axis=1).groupby(level="station").any()
        suitable = [s for s in stations if found.get(s, False)]
        if suitable == stations:
            return ts
        return fetch(suitable) if suitable else None

    return complete


class LibraryClimateSource:
    """
    Trends through ``ms.trend()``
    """

    def trends(self, station_id: str, request: TimeSeriesRequest) -> TrendsData:
        ts = LibraryTimeSeriesSource._series(station_id, request)
        trends = {
            p: trend
            for p in request.parameters
            if (trend := ms.trend(ts, p)) is not None
        }
        return TrendsData(trends, ts.fetch(sources=True) if trends else None)
