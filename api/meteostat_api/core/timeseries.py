"""
Time series: hourly, daily, monthly and annual data and climate normals

The functions here are shared by station and point data.
"""

import math
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any
from zoneinfo import ZoneInfo

import meteostat as ms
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
    Trend,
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

# Trends are small numbers, e.g. inches per decade
TREND_DECIMALS = 4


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
    anomalies: bool
    trends: bool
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
    anomalies: bool | None = None,
    trends: bool | None = None,
) -> Options:
    """
    Validate the arguments of a time series request
    """
    settings = context.settings
    selected = validation.parameters(parameters, granularity)
    system = validation.units(units)
    include_model = model is not False
    include_sources = bool(sources)
    if trends and granularity is not Granularity.ANNUAL:
        raise ValidationError.param(
            "trends", "'trends' is only supported for annual data"
        )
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
        anomalies=bool(anomalies),
        trends=bool(trends),
        request=TimeSeriesRequest(
            granularity=str(granularity),
            parameters=selected,
            start=period.start,
            end=period.end,
            model=include_model,
            anomalies=bool(anomalies),
            trends=bool(trends),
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
    anomalies: bool = False,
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
    differences: dict[str, list[Any]] = {}
    if anomalies:
        for p in parameters:
            if f"{p}_anomaly" in df.columns:
                # Not converted like the values: differences have no offset,
                # e.g. between °C and °F, and daily ones of totals are small
                factor = catalog.scale(p, granularity, units)
                anomaly = df[f"{p}_anomaly"] * factor
                differences[p] = anomaly.round(DECIMALS).tolist()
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
        if anomalies:
            values["anomalies"] = {p: _clean(v[i]) for p, v in differences.items()}
        if sources:
            values["sources"] = origin
        result.append(DataRow(**values))
    return result


def _selected(df: pd.DataFrame | None, parameters: list[str]) -> pd.DataFrame | None:
    """
    Only the requested parameters with their sources and anomalies
    """
    if df is None or df.empty:
        return None
    suffixes = ("", "_source", "_anomaly")
    columns = [f"{p}{suffix}" for p in parameters for suffix in suffixes]
    columns = [c for c in columns if c in df.columns]
    return df[columns]


def meta(
    df: pd.DataFrame | None,
    granularity: Granularity,
    parameters: list[str],
    units: Units,
    normals: pd.DataFrame | None = None,
) -> TimeSeriesMeta:
    """
    Meta data of a time series: units and the contributing providers, also of
    the climate normals it's compared with
    """
    providers = sorted({*providers_of(df), *providers_of(normals)})
    base = data_meta(parameters, granularity, units, providers)
    return TimeSeriesMeta(**base.model_dump())


def _monthly_normals(
    df: pd.DataFrame | None, parameters: list[str], units: Units
) -> dict[str, list[float | None]] | None:
    """
    Climate normals of the parameters which have any, January to December
    """
    if df is None:
        return None
    df = df.reindex(range(1, 13))
    result = {}
    for p in parameters:
        if p in df.columns and df[p].notna().any():
            convert = _value_converter(p, Granularity.NORMALS, units)
            result[p] = [convert(value) for value in df[p].tolist()]
    return result or None


def _years(period: tuple[int, int] | None) -> Period | None:
    return Period(start=period[0], end=period[1]) if period else None


def _trends(trends: dict[str, ms.Trend], opts: Options) -> dict[str, Trend]:
    """
    Trends in the requested units
    """
    result = {}
    for parameter in opts.parameters:
        trend = trends.get(parameter)
        if trend is None:
            continue
        # Differences are converted by a factor, as unit conversions are rounded
        factor = catalog.scale(parameter, opts.granularity, opts.units)
        convert = catalog.converter(parameter, opts.granularity, opts.units)
        offset = convert(0) if convert else 0
        result[parameter] = Trend(
            start=trend.start,
            end=trend.end,
            slope=round(trend.slope * factor, TREND_DECIMALS),
            start_value=round(trend.start_value * factor + offset, TREND_DECIMALS),
            end_value=round(trend.end_value * factor + offset, TREND_DECIMALS),
            significant=trend.significant,
        )
    return result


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
    max_age = (
        caching.INCOMPLETE
        if data.incomplete
        else caching.timeseries(opts.granularity, end)
    )
    normals = data.normals if df is not None else None
    details = meta(df, opts.granularity, opts.parameters, opts.units, normals)
    if opts.anomalies:
        details.normals = _monthly_normals(normals, opts.parameters, opts.units)
        details.normals_period = (
            _years(data.normals_period) if details.normals else None
        )
    if opts.trends:
        details.trends = _trends(data.trends or {}, opts)
    return TimeSeriesResponse(
        meta=details,
        data=rows(
            df,
            opts.granularity,
            opts.parameters,
            opts.units,
            opts.timezone,
            opts.sources,
            opts.anomalies,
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
    anomalies: bool | None = None,
    trends: bool | None = None,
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
        anomalies,
        trends,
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
    # The requested period, None for the latest one with enough data
    period: tuple[int, int] | None


def normals_options(
    start: int | str | None,
    end: int | str | None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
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
    # None: the latest reference period with enough data
    used = requested or (None, None)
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
    ).cache(
        caching.INCOMPLETE if data and data.incomplete else caching.normals(period[1])
    )


def station_normals(
    context: Context,
    station: str,
    start: int | str | None = None,
    end: int | str | None = None,
    parameters: ListValue = None,
    units: str | None = None,
    model: bool | None = None,
) -> NormalsResponse:
    """
    Get a weather station's climate normals

    Without ``start`` and ``end``, the latest reference period with enough
    data applies. Periods shorter than ``MS_API_NORMALS_MIN_YEARS`` return no
    data.
    """
    record = require_station(context, station)
    opts = normals_options(start, end, parameters, units, model)
    if too_short(context, opts.period):
        return normals_response(opts, None)
    data = context.sources.timeseries.station(record.id, opts.request)
    return normals_response(opts, data)
