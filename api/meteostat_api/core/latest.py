"""
Latest observations

The newest value of each parameter within the maximum age
(``MS_API_LATEST_MAX_AGE``), from the real-time observations aggregated to
hourly records. Values are raw observations: not validated, and without
model data.
"""

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from typing import Any

import pandas as pd

from meteostat_api.core import validation
from meteostat_api.core.catalog import Granularity, Units
from meteostat_api.core.context import Context
from meteostat_api.core.meta import data_meta
from meteostat_api.core.models import LatestResponse, LatestRow, LatestSource
from meteostat_api.core.stations import require_station
from meteostat_api.core.timeseries import clean, time_formatter, value_converter
from meteostat_api.core.validation import ListValue

# Observations count towards the next full hour (e.g. 08:50 towards 09:00),
# so the newest hourly record may be up to an hour ahead
LOOKAHEAD = timedelta(hours=1)


@dataclass(frozen=True)
class LatestOptions:
    """
    Validated options of a latest observations request
    """

    parameters: list[str]
    units: Units
    timezone: str
    sources: bool
    start: datetime
    end: datetime


def latest_options(
    context: Context,
    parameters: ListValue = None,
    units: str | None = None,
    tz: str | None = None,
    sources: bool | None = None,
    now: datetime | None = None,
) -> LatestOptions:
    """
    Validate the arguments of a latest observations request
    """
    now = now or datetime.now(timezone.utc)
    return LatestOptions(
        parameters=validation.parameters(parameters, Granularity.HOURLY),
        units=validation.units(units),
        timezone=validation.timezone(tz),
        sources=bool(sources),
        start=now - timedelta(seconds=context.settings.latest_max_age),
        end=now + LOOKAHEAD,
    )


@dataclass(frozen=True)
class Latest:
    """
    The newest values of a station
    """

    row: LatestRow
    parameters: list[str]
    providers: list[str]


def newest(df: pd.DataFrame | None, opts: LatestOptions) -> Latest | None:
    """
    Pick the newest value of each parameter from hourly observations
    """
    if df is None or df.empty:
        return None
    df = df.sort_index()
    index = pd.DatetimeIndex(df.index)
    if index.tz is None:
        index = index.tz_localize("UTC")
    within = (index >= opts.start) & (index <= opts.end)
    time = time_formatter(Granularity.HOURLY, opts.timezone)
    values: dict[str, Any] = {}
    origin: dict[str, LatestSource] = {}
    providers: set[str] = set()
    newest_time = None
    for parameter in opts.parameters:
        if parameter not in df.columns:
            continue
        column = df[parameter][within]
        available = column[column.notna()]
        if available.empty:
            continue
        stamp = index[within][column.notna().to_numpy()][-1]
        value = value_converter(parameter, Granularity.HOURLY, opts.units)(
            available.iloc[-1]
        )
        if value is None:
            continue
        values[parameter] = value
        source_column = f"{parameter}_source"
        source = (
            clean(df[source_column][within][column.notna()].iloc[-1])
            if source_column in df.columns
            else None
        )
        if source:
            providers.update(str(source).split())
            origin[parameter] = LatestSource(time=time(stamp), source=str(source))
        newest_time = stamp if newest_time is None else max(newest_time, stamp)
    if newest_time is None:
        return None
    row: dict[str, Any] = {"time": time(newest_time), **values}
    if opts.sources:
        row["sources"] = origin
    return Latest(
        row=LatestRow(**row), parameters=list(values), providers=sorted(providers)
    )


def latest_response(opts: LatestOptions, latest: Latest | None) -> LatestResponse:
    """
    Build a latest observations response
    """
    if latest is None:
        return LatestResponse(
            meta=data_meta([], Granularity.HOURLY, opts.units, []), data=None
        )
    return LatestResponse(
        meta=data_meta(
            latest.parameters, Granularity.HOURLY, opts.units, latest.providers
        ),
        data=latest.row,
    )


def station_latest(
    context: Context,
    station: str,
    parameters: ListValue = None,
    units: str | None = None,
    timezone: str | None = None,
    sources: bool | None = None,
    now: datetime | None = None,
) -> LatestResponse:
    """
    Get a weather station's latest observations
    """
    record = require_station(context, station)
    opts = latest_options(context, parameters, units, timezone, sources, now)
    df = context.sources.observations.hourly(
        record.id, opts.start, opts.end, opts.parameters
    )
    return latest_response(opts, newest(df, opts))
