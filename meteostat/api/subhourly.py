"""
Sub-Hourly Time Series Data

Access sub-hourly time series data for one or multiple weather stations.
"""

from typing import List, Optional
from datetime import datetime, date

import pandas as pd

from meteostat.core.data import data_service
from meteostat.enumerations import Parameter, Provider, Granularity
from meteostat.typing import Station, Request
from meteostat.api.hourly import DEFAULT_PARAMETERS
from meteostat.api.point import Point
from meteostat.api.timeseries import TimeSeries
from meteostat.utils.parsers import parse_station, parse_time


def subhourly(
    station: str | Station | Point | List[str | Station | Point] | pd.DataFrame,
    start: Optional[datetime | date],
    end: Optional[datetime | date],
    timezone: Optional[str] = None,
    parameters: Optional[List[Parameter]] = None,
    providers: Optional[List[Provider]] = None,
    model: Optional[bool] = None,
) -> TimeSeries:
    """
    Access sub-hourly time series data.

    Unlike hourly data, sub-hourly data is not aggregated to a regular
    frequency: times are those of the original reports (e.g. 08:50 for METAR
    reports), and different sources can report at different times. Hourly
    providers can be used, too (with all times on the full hour).

    Some parameters (e.g. precipitation, sunshine duration and peak wind gust)
    can cover different intervals depending on the source.

    Parameters
    ----------
    station : str, Station, Point, List[str | Station | Point], pd.DataFrame
        Weather station(s) or Point(s) to query data for. Can be a single station/point or a list.
        Points are converted to virtual stations (with IDs like $0001, $0002, etc.) and only work
        with geo-location providers.
    start : datetime, date, optional
        Start date for the data query. If None, the earliest available date will be used.
    end : datetime, date, optional
        End date for the data query. If None, the latest available date will be used.
    timezone : str, optional
        Time zone for the data query. If None, UTC will be used.
    parameters : List[Parameter], optional
        List of parameters to include in the data query. Defaults to a set of common parameters.
    providers : List[Provider], optional
        List of data providers to use for the query. Defaults to Meteostat's
        real-time observations (``Provider.OBSERVATIONS``), which cover the
        last few days and are updated every few minutes.
    model : bool, optional
        Include model, forecast and reanalysis data (e.g. DWD MOSMIX, ERA5),
        whether it comes from a provider directly or from Meteostat's
        merged data. Defaults to ``config.include_model_data``.

    Returns
    -------
    TimeSeries
        A TimeSeries object containing the sub-hourly data for the specified stations and parameters.
    """
    if parameters is None:
        parameters = DEFAULT_PARAMETERS
    if providers is None:
        providers = [Provider.OBSERVATIONS]

    req = Request(
        granularity=Granularity.SUBHOURLY,
        providers=providers,
        parameters=parameters,
        station=parse_station(station),
        start=parse_time(start, timezone),
        end=parse_time(end, timezone, is_end=True),
        timezone=timezone,
        model=model,
    )

    return data_service.fetch(req)
