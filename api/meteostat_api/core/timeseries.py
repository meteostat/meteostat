"""
Time series: hourly, daily, monthly and annual data and climate normals

The functions here are shared by station and point data.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from zoneinfo import ZoneInfo

import pandas as pd

from meteostat_api.core import caching, catalog, validation
from meteostat_api.core.catalog import Granularity, Units
from meteostat_api.core.context import Context
from meteostat_api.core.errors import ValidationError
from meteostat_api.core.meta import data_meta, providers_of
from meteostat_api.core.models import (
    DataRow,
    NormalsMeta,
    NormalsResponse,
    Period,
    TimeSeriesMeta,
    TimeSeriesResponse,
)
from meteostat_api.core.stations import require_station
from meteostat_api.core.validation import ListValue
from meteostat_api.sources import TimeSeriesData, TimeSeriesRequest

# Granularities of time series (normals have their own functions)
SERIES = (
    Granularity.HOURLY,
    Granularity.DAILY,
    Granularity.MONTHLY,
    Granularity.ANNUAL,
)

# Decimal places of returned values (after unit conversion)
DECIMALS = 3


def parse_granularity(value: Granularity | str | None) -> Granularity:
    """
    Validate the granularity of a time series
    """
    if isinstance(value, Granularity) and value in SERIES:
        return value
    allowed = [str(g) for g in SERIES]
    text = str(value or "").strip().lower()
    if text not in allowed:
        raise ValidationError.param(
            "granularity",
            f"Invalid granularity '{value}'. Allowed values: {', '.join(allowed)}",
        )
    return Granularity(text)


@dataclass(frozen=True)
class Options:
    """
    Validated options of a time series request
    """

    granularity: Granularity
    parameters: list[str]
    units: Units
    model: bool
    timezone: str
    sources: bool
    normals: bool
    request: TimeSeriesRequest


def options(
    context: Context,
    granularity: Granularity,
    start: str | None,
    end: str | None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
    timezone: str | None = None,
    sources: bool | None = None,
    normals: bool | None = None,
) -> Options:
    """
    Validate the arguments of a time series request
    """
    settings = context.settings
    selected = validation.parameters(parameters, granularity)
    system = validation.units(units)
    include_model = model is not False
    include_sources = bool(sources)
    if granularity is Granularity.HOURLY:
        tz = validation.timezone(timezone)
        period = validation.hourly_period(start, end, tz, settings.hourly_max_days)
    else:
        if timezone is not None and timezone.strip():
            raise ValidationError.param(
                "timezone", "'timezone' is only supported for hourly data"
            )
        tz = "UTC"
        if granularity is Granularity.DAILY:
            period = validation.daily_period(start, end, settings.daily_max_days)
        elif granularity is Granularity.MONTHLY:
            period = validation.monthly_period(start, end)
        else:
            period = validation.annual_period(start, end)
    return Options(
        granularity=granularity,
        parameters=selected,
        units=system,
        model=include_model,
        timezone=tz,
        sources=include_sources,
        normals=bool(normals),
        request=TimeSeriesRequest(
            granularity=str(granularity),
            parameters=selected,
            start=period.start,
            end=period.end,
            model=include_model,
            normals=bool(normals),
        ),
    )


def _time_formatter(granularity: Granularity, tz: str) -> Callable[[Any], str | int]:
    if granularity is Granularity.HOURLY:
        zone = ZoneInfo(tz)

        def hourly(value: Any) -> str:
            stamp = pd.Timestamp(value)
            if stamp.tzinfo is None:
                stamp = stamp.tz_localize("UTC")
            return stamp.tz_convert(zone).isoformat()

        return hourly
    if granularity is Granularity.DAILY:
        return lambda value: pd.Timestamp(value).strftime("%Y-%m-%d")
    if granularity is Granularity.MONTHLY:
        return lambda value: pd.Timestamp(value).strftime("%Y-%m")
    if granularity is Granularity.ANNUAL:
        return lambda value: pd.Timestamp(value).strftime("%Y")
    return lambda value: int(value)


def _clean(value: Any) -> Any:
    """
    Convert a DataFrame value to a JSON-compatible Python value
    """
    if value is None or value is pd.NA:
        return None
    if hasattr(value, "item"):
        value = value.item()
    if isinstance(value, float) and math.isnan(value):
        return None
    return value


def _value_converter(
    parameter: str, granularity: Granularity, units: Units
) -> Callable[[Any], Any]:
    convert = catalog.converter(parameter, granularity, units)
    integer = catalog.is_integer(parameter, granularity) and convert is None

    def value(raw: Any) -> Any:
        raw = _clean(raw)
        if raw is None:
            return None
        if convert is not None:
            raw = convert(raw)
            if raw is None:
                return None
        if integer:
            return round(raw)
        return round(float(raw), DECIMALS)

    return value


def rows(
    df: pd.DataFrame | None,
    granularity: Granularity,
    parameters: list[str],
    units: Units,
    tz: str = "UTC",
    sources: bool = False,
    normals: bool = False,
) -> list[DataRow]:
    """
    Convert a metric DataFrame (with source columns) to data rows in a unit
    system. Every row has every requested parameter (null if missing).
    """
    if df is None or df.empty:
        return []
    df = df.sort_index()
    time = _time_formatter(granularity, tz)
    converters = {p: _value_converter(p, granularity, units) for p in parameters}
    columns = {p: df[p].tolist() if p in df.columns else None for p in parameters}
    source_columns = {
        p: df[f"{p}_source"].tolist() if f"{p}_source" in df.columns else None
        for p in parameters
    }
    compared = {}
    if normals:
        for p in parameters:
            if f"{p}_normal" in df.columns:
                factor = catalog.scale(p, granularity, units)
                convert = catalog.converter(p, granularity, units)
                offset = convert(0) if convert else 0
                # Not converted like the values, which are rounded: daily and
                # hourly normals of totals are small. Differences have no
                # offset, e.g. between °C and °F.
                normal = df[f"{p}_normal"] * factor + offset
                anomaly = df[f"{p}_anomaly"] * factor
                compared[p] = (
                    normal.round(DECIMALS).tolist(),
                    anomaly.round(DECIMALS).tolist(),
                )
    result = []
    for i, index in enumerate(df.index):
        values: dict[str, Any] = {"time": time(index)}
        origin: dict[str, str] = {}
        for parameter in parameters:
            column = columns[parameter]
            value = converters[parameter](column[i]) if column is not None else None
            values[parameter] = value
            source_column = source_columns[parameter]
            if sources and value is not None and source_column is not None:
                source = _clean(source_column[i])
                if source:
                    origin[parameter] = str(source)
        if normals:
            values["normals"] = {
                p: _clean(normal[i]) for p, (normal, _) in compared.items()
            }
            values["anomalies"] = {
                p: _clean(anomaly[i]) for p, (_, anomaly) in compared.items()
            }
        if sources:
            values["sources"] = origin
        result.append(DataRow(**values))
    return result


def _selected(df: pd.DataFrame | None, parameters: list[str]) -> pd.DataFrame | None:
    """
    Only the requested parameters with their sources and normals
    """
    if df is None or df.empty:
        return None
    suffixes = ("", "_source", "_normal", "_anomaly", "_normal_source")
    columns = [f"{p}{suffix}" for p in parameters for suffix in suffixes]
    columns = [c for c in columns if c in df.columns]
    return df[columns]


def meta(
    df: pd.DataFrame | None,
    granularity: Granularity,
    parameters: list[str],
    units: Units,
) -> TimeSeriesMeta:
    """
    Meta data of a time series: units and the contributing providers
    """
    base = data_meta(parameters, granularity, units, providers_of(df))
    return TimeSeriesMeta(**base.model_dump())


def _years(period: tuple[int, int] | None) -> Period | None:
    return Period(start=period[0], end=period[1]) if period else None


def response(opts: Options, data: TimeSeriesData) -> TimeSeriesResponse:
    """
    Build a time series response from source data
    """
    df = _selected(data.df, opts.parameters)
    if df is not None:
        # Periods without any data are left out
        values = [p for p in opts.parameters if p in df.columns]
        df = df[df[values].notna().any(axis=1)]
    end = opts.request.end
    # Years are for climate normals only
    assert not isinstance(end, int)
    max_age = caching.timeseries(opts.granularity, end)
    details = meta(df, opts.granularity, opts.parameters, opts.units)
    if opts.normals:
        details.normals_period = _years(data.normals_period)
    return TimeSeriesResponse(
        meta=details,
        data=rows(
            df,
            opts.granularity,
            opts.parameters,
            opts.units,
            opts.timezone,
            opts.sources,
            opts.normals,
        ),
    ).cache(max_age)


def station_timeseries(
    context: Context,
    station: str,
    granularity: Granularity | str,
    start: str | None = None,
    end: str | None = None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
    timezone: str | None = None,
    sources: bool | None = None,
    normals: bool | None = None,
) -> TimeSeriesResponse:
    """
    Get a weather station's hourly, daily, monthly or annual data
    """
    granularity = parse_granularity(granularity)
    record = require_station(context, station)
    opts = options(
        context,
        granularity,
        start,
        end,
        parameters,
        units,
        model,
        timezone,
        sources,
        normals,
    )
    data = context.sources.timeseries.station(record.id, opts.request)
    return response(opts, data)


@dataclass(frozen=True)
class NormalsOptions:
    """
    Validated options of a climate normals request
    """

    parameters: list[str]
    units: Units
    request: TimeSeriesRequest
    # The requested period, None for the default or the latest one
    period: tuple[int, int] | None


def normals_options(
    start: int | str | None,
    end: int | str | None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
    latest: bool | None = None,
) -> NormalsOptions:
    """
    Validate the arguments of a climate normals request
    """
    selected = validation.parameters(parameters, Granularity.NORMALS)
    system = validation.units(units)
    period = validation.normals_period(start, end)
    requested = (
        (int(period.start), int(period.end))  # type: ignore[arg-type]
        if period.start is not None
        else None
    )
    if latest and requested:
        raise ValidationError.param(
            "latest", "'latest' can't be combined with 'start' and 'end'"
        )
    used = requested or ((None, None) if latest else catalog.DEFAULT_NORMALS_PERIOD)
    return NormalsOptions(
        parameters=selected,
        units=system,
        period=requested,
        request=TimeSeriesRequest(
            granularity=str(Granularity.NORMALS),
            parameters=selected,
            start=used[0],
            end=used[1],
            model=model is not False,
        ),
    )


def too_short(context: Context, period: tuple[int, int] | None) -> bool:
    """
    Whether a custom period is shorter than the configured minimum
    """
    if period is None:
        return False
    return period[1] - period[0] + 1 < context.settings.normals_min_years


def normals_response(
    opts: NormalsOptions, data: TimeSeriesData | None
) -> NormalsResponse:
    """
    Build a climate normals response (``data`` is None below the minimum
    period length)
    """
    df = _selected(data.df, opts.parameters) if data else None
    base = meta(df, Granularity.NORMALS, opts.parameters, opts.units)
    period = (
        opts.period
        or (data.normals_period if data else None)
        or catalog.DEFAULT_NORMALS_PERIOD
    )
    return NormalsResponse(
        meta=NormalsMeta(
            **base.model_dump(exclude_unset=True),
            period=Period(start=period[0], end=period[1]),
            climate=data.climate if data else None,
            completeness=(data.completeness or 0) if data else 0,
        ),
        data=rows(df, Granularity.NORMALS, opts.parameters, opts.units),
    ).cache(caching.NORMALS)


def station_normals(
    context: Context,
    station: str,
    start: int | str | None = None,
    end: int | str | None = None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
    latest: bool | None = None,
) -> NormalsResponse:
    """
    Get a weather station's climate normals

    Without ``start`` and ``end``, the library's default reference period
    applies, or with ``latest`` the latest one with enough data. Periods
    shorter than ``MS_API_NORMALS_MIN_YEARS`` return no
    data.
    """
    record = require_station(context, station)
    opts = normals_options(start, end, parameters, units, model, latest)
    if too_short(context, opts.period):
        return normals_response(opts, None)
    data = context.sources.timeseries.station(record.id, opts.request)
    return normals_response(opts, data)
