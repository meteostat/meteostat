"""
Annual Time Series Data

Access annual time series data for one or multiple weather stations.
"""

from datetime import datetime
from typing import List, Optional

import pandas as pd

from meteostat.api.monthly import DEFAULT_PARAMETERS, monthly
from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries
from meteostat.core.aggregation import reshape_aggregated
from meteostat.core.parameters import parameter_service
from meteostat.core.schema import schema_service
from meteostat.enumerations import Granularity, Parameter, Provider
from meteostat.providers.meteostat.monthly import SETTLING_TIME
from meteostat.typing import Station
from meteostat.utils.data import aggregate_sources_by
from meteostat.utils.parsers import parse_year

# How monthly values are aggregated to a year (default: mean)
AGGREGATIONS: dict[str, str] = {
    Parameter.TXMN: "min",
    Parameter.TXMX: "max",
    Parameter.PRCP: "sum",
    Parameter.TSUN: "sum",
}


def annual(
    station: str | Station | Point | List[str | Station | Point] | pd.DataFrame,
    start: Optional[int] = None,
    end: Optional[int] = None,
    parameters: Optional[List[Parameter]] = None,
    providers: Optional[List[Provider]] = None,
    model: Optional[bool] = None,
) -> TimeSeries:
    """
    Access annual time series data.

    Annual data is aggregated from monthly data: the mean of the monthly
    values for temperatures and air pressure, the total for precipitation and
    sunshine duration, and the minimum or maximum for absolute temperature
    extremes. A year only has a value for a parameter if all twelve months do.
    The current year is not included until it is over and the data of December
    is complete, a few days later.

    Parameters
    ----------
    station : str, Station, Point, List[str | Station | Point], pd.DataFrame
        Weather station(s) or Point(s) to query data for. Can be a single station/point or a list.
        Points are converted to virtual stations (with IDs like $0001, $0002, etc.) and only work
        with geo-location providers.
    start : int, optional
        First year of the data query. If None, the earliest available year will be used.
    end : int, optional
        Last year of the data query (inclusive). If None, the latest available year will be used.
    parameters : List[Parameter], optional
        List of parameters to include in the data query. Defaults to a set of common parameters.
    providers : List[Provider], optional
        List of (monthly) data providers to use for the query. Defaults to the monthly provider.
    model : bool, optional
        Include model, forecast and reanalysis data (e.g. DWD MOSMIX, ERA5),
        whether it comes from a provider directly or from Meteostat's
        merged data. Defaults to ``config.include_model_data``.

    Returns
    -------
    TimeSeries
        A TimeSeries object containing the annual data for the specified
        stations and parameters. Rows are indexed by January 1st of each year.
    """
    if parameters is None:
        parameters = DEFAULT_PARAMETERS
    parameters = parameter_service.filter_parameters(Granularity.ANNUAL, parameters)

    # Fetch monthly data for the specified stations and parameters
    ts = monthly(
        station,
        parse_year(start) if start is not None else None,
        parse_year(end, True) if end is not None else None,
        parameters=parameters,
        providers=providers,
        model=model,
    )

    return TimeSeries(
        granularity=Granularity.ANNUAL,
        stations=ts.stations,
        df=_aggregate(ts, parameters),
        # Only the requested period: without one, it's that of the annual data
        start=ts.start if start is not None else None,
        end=ts.end if end is not None else None,
        multi_station=ts._multi_station,
    )


def _aggregate(ts: TimeSeries, parameters: List[Parameter]) -> Optional[pd.DataFrame]:
    """
    Aggregate monthly to annual data, None if there are no complete years
    """
    df = ts.fetch(sources=True)

    if df is None or df.empty:
        return None

    # Add station level if only a single station is provided
    if not ts._multi_station:
        df = pd.concat([df], keys=[ts.stations.index[0]], names=["station"])

    # A month may already have a value, based on its first days. December is
    # complete a few days after the end of the year.
    current_year = (datetime.now() - SETTLING_TIME).year
    df = df[df.index.get_level_values("time").year < current_year].copy()

    # The first day of each month's year
    time = pd.DatetimeIndex(df.index.get_level_values("time"))
    df["year"] = time.to_period("Y").to_timestamp().as_unit("ns")
    keys = ["station", "year"]
    grouped = df.groupby(keys)

    columns = [str(p) for p in parameters if str(p) in df.columns]
    source_columns = [f"{c}_source" for c in columns]
    values = pd.DataFrame(
        {
            # Missing unless all twelve months have a value
            column: grouped[column]
            .agg(AGGREGATIONS.get(column, "mean"))
            .where(grouped[column].count() == 12)
            for column in columns
        }
    ).dropna(how="all")

    if values.empty:
        return None

    sources = aggregate_sources_by(df, keys, source_columns).loc[values.index]
    result = pd.concat([values, sources], axis=1).rename_axis(index={"year": "time"})

    result = reshape_aggregated(result, parameters, Granularity.ANNUAL)

    # Like other granularities: parameters without any value are empty columns
    result = schema_service.purge(schema_service.fill(result, parameters), parameters)
    return schema_service.format(result, Granularity.ANNUAL)
