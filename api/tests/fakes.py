"""
Offline data sources for tests

The station source is the default implementation, reading the offline test
data instead of the library's Parquet files. Time series and observations
come from fakes with the same behavior as the library-based sources.
"""

from datetime import datetime, timezone

import pandas as pd

from meteostat_api.sources import (
    PointRequest,
    TimeSeriesData,
    TimeSeriesRequest,
)
from meteostat_api.sources.library import LibraryStationSource
from tests import data


def station_source() -> LibraryStationSource:
    return LibraryStationSource(stations=data.stations, inventory=data.inventory)


def _select(df: pd.DataFrame, parameters: list[str]) -> pd.DataFrame:
    columns = []
    for parameter in parameters:
        if parameter in df.columns:
            columns += [parameter, f"{parameter}_source"]
    return df[columns]


def _within(df: pd.DataFrame, request: TimeSeriesRequest) -> pd.DataFrame:
    index = df.index
    start, end = request.start, request.end
    if request.granularity == "hourly":
        index = index.tz_localize("UTC")
        df = df.set_axis(index.rename("time"))
        start = pd.Timestamp(start).tz_convert("UTC")
        end = pd.Timestamp(end).tz_convert("UTC")
    else:
        start = pd.Timestamp(start) if start else None
        end = pd.Timestamp(end) if end else None
    mask = pd.Series(True, index=df.index)
    if start is not None:
        mask &= df.index >= start
    if end is not None:
        mask &= df.index <= end
    return df[mask.to_numpy()]


def _average(frames: list[pd.DataFrame]) -> pd.DataFrame:
    """
    Average of several stations' data, with the first source of each value
    (instead of interpolation)
    """
    combined = pd.concat(frames)
    values = [c for c in combined.columns if not c.endswith("_source")]
    df = combined[values].groupby(level=0).mean().round(1)
    sources = combined[[f"{v}_source" for v in values]].groupby(level=0).first()
    df = pd.concat([df, sources], axis=1)
    return df[[c for v in values for c in (v, f"{v}_source")]]


def _normals(df: pd.DataFrame, period: tuple[int, int]) -> pd.DataFrame:
    df = df[(df.index.year >= period[0]) & (df.index.year <= period[1])]
    values = [c for c in df.columns if not c.endswith("_source")]
    result = df[values].groupby(df.index.month).mean().round(1)
    for column in values:
        result[f"{column}_source"] = "dwd_monthly"
    result.index.name = "time"
    return result[[c for p in values for c in (p, f"{p}_source")]]


class FakeTimeSeriesSource:
    """
    Time series from the offline test data
    """

    def __init__(self) -> None:
        self.requests: list[tuple[object, TimeSeriesRequest]] = []

    def _fetch(self, station_id: str, request: TimeSeriesRequest) -> TimeSeriesData:
        granularity = request.granularity
        if granularity == "normals":
            period = (request.start, request.end)
            monthly = data.timeseries("monthly", station_id)
            if monthly is None:
                return TimeSeriesData(df=None, completeness=0)
            monthly = _select(monthly, request.parameters)
            within = monthly[
                (monthly.index.year >= period[0]) & (monthly.index.year <= period[1])
            ]
            months = (period[1] - period[0] + 1) * 12
            completeness = round(
                100
                * sum(within[p].notna().sum() / months for p in request.parameters)
                / len(request.parameters)
            )
            df = _normals(monthly, period)
            return TimeSeriesData(
                df=df if not df.empty else None,
                completeness=completeness,
            )
        df = data.timeseries(granularity, station_id)
        if df is None:
            return TimeSeriesData(df=None)
        df = _within(_select(df, request.parameters), request)
        return TimeSeriesData(df=df if not df.empty else None)

    def station(self, station_id: str, request: TimeSeriesRequest) -> TimeSeriesData:
        self.requests.append((station_id, request))
        return self._fetch(station_id, request)

    def point(self, point: PointRequest, request: TimeSeriesRequest) -> TimeSeriesData:
        """
        Average of the stations' data (instead of interpolation)
        """
        self.requests.append((point, request))
        used: dict[str, TimeSeriesData] = {}
        for station in point.stations:
            if len(used) >= point.limit:
                break
            result = self._fetch(station, request)
            if result.df is not None:
                used[station] = result
        if not used:
            normals = request.granularity == "normals"
            return TimeSeriesData(
                df=None, completeness=0 if normals else None, stations=[]
            )
        first = next(iter(used.values()))
        return TimeSeriesData(
            df=_average([r.df for r in used.values() if r.df is not None]),
            completeness=first.completeness,
            stations=list(used),
        )


class FakeObservationSource:
    """
    Observations set by tests, per station
    """

    def __init__(self) -> None:
        self.data: dict[str, pd.DataFrame] = {}
        self.requests: list[tuple[str, datetime, datetime]] = []

    def add(self, station_id: str, rows: dict[datetime, dict]) -> None:
        """
        Add hourly observations: {time: {"temp": (value, source), ...}}
        """
        records = {}
        for time, values in rows.items():
            record = {}
            for parameter, (value, source) in values.items():
                record[parameter] = value
                record[f"{parameter}_source"] = source
            records[pd.Timestamp(time).tz_convert("UTC")] = record
        df = pd.DataFrame.from_dict(records, orient="index").sort_index()
        df.index.name = "time"
        self.data[station_id] = df

    def hourly(
        self, station_id: str, start: datetime, end: datetime, parameters: list[str]
    ) -> pd.DataFrame | None:
        self.requests.append((station_id, start, end))
        df = self.data.get(station_id)
        if df is None:
            return None
        df = df[(df.index >= start) & (df.index <= end)]
        columns = [c for p in parameters if p in df.columns for c in (p, f"{p}_source")]
        df = df[columns].dropna(how="all")
        return df if not df.empty else None


def utc(*args: int) -> datetime:
    return datetime(*args, tzinfo=timezone.utc)
