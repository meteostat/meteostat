"""
Climate analysis: trends of annual data
"""

from meteostat_api.core import caching, catalog, timeseries
from meteostat_api.core.catalog import Granularity
from meteostat_api.core.context import Context
from meteostat_api.core.meta import data_meta, providers_of
from meteostat_api.core.models import (
    Trend,
    TrendsResponse,
)
from meteostat_api.core.stations import require_station
from meteostat_api.core.validation import ListValue
from meteostat_api.sources import TrendsData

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
    result = context.sources.climate.trends(record.id, opts.request)
    data = []
    for parameter in opts.parameters:
        trend = result.trends.get(parameter)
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
    included = [trend.parameter for trend in data]
    return TrendsResponse(
        meta=data_meta(
            included, Granularity.ANNUAL, opts.units, _providers(result, included)
        ),
        data=data,
    ).cache(caching.NORMALS)


def _providers(result: TrendsData, parameters: list[str]) -> list[str]:
    """
    The providers of the parameters with a trend
    """
    if result.df is None:
        return []
    columns = [f"{p}_source" for p in parameters]
    return providers_of(result.df[[c for c in columns if c in result.df.columns]])
