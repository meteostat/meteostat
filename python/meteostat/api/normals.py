"""
Climate Normals

Access climate normals data for one or multiple weather stations.
"""

from math import ceil
from typing import List, Optional

import pandas as pd

from meteostat.enumerations import Parameter, Provider, Granularity
from meteostat.core.aggregation import reshape_aggregated
from meteostat.core.providers import provider_service
from meteostat.core.normals import EXTREMES, PERIODS, find_latest
from meteostat.api.monthly import DEFAULT_PARAMETERS, monthly
from meteostat.api.timeseries import TimeSeries
from meteostat.typing import Station
from meteostat.api.point import Point
from meteostat.utils.data import aggregate_sources_by
from meteostat.utils.parsers import parse_year


# Missing years which are always allowed by default, for short periods
MIN_MISSING = 3


def normals(
    station: str | Station | Point | List[str | Station | Point] | pd.DataFrame,
    start: Optional[int] = None,
    end: Optional[int] = None,
    parameters: Optional[List[Parameter]] = None,
    providers: Optional[List[Provider]] = None,
    max_missing: Optional[int] = None,
    model: Optional[bool] = None,
) -> TimeSeries:
    """
    Access climate normals data.

    Parameters
    ----------
    station : str, Station, Point, List[str | Station | Point], pd.DataFrame
        Weather station(s) or Point(s) to query data for. Can be a single station/point or a list.
        Points are converted to virtual stations (with IDs like $0001, $0002, etc.) and only work
        with geo-location providers.
    start : int, optional
        Start year for the data query. Without ``start`` and ``end``, the
        latest reference period with enough data is used: 1991-2020 or, e.g.
        for closed stations, an earlier one (in steps of ten years, down to
        1881-1910). The period is the same for all stations, and temperature
        decides whether there's enough data (if requested and available).
        Defaults to 1991 if only ``end`` is given.
    end : int, optional
        End year for the data query. Defaults to 2020 if only ``start`` is
        given.
    parameters : List[Parameter], optional
        List of parameters to include in the data query. Defaults to a set of common parameters.
    providers : List[Provider], optional
        List of data providers to use for the query. Defaults to the monthly provider.
    max_missing : int, optional
        Maximum number of years without a value for a calendar month and parameter
        allowed when calculating the mean. Defaults to a fifth of the years (6 of
        30), but at least 3.
    model : bool, optional
        Include model, forecast and reanalysis data (e.g. DWD MOSMIX, ERA5),
        whether it comes from a provider directly or from Meteostat's
        merged data. It's only used for parameters without enough
        observations in the period. Defaults to ``config.include_model_data``.

    Returns
    -------
    TimeSeries
        A TimeSeries object containing the climate normals data for the specified
        stations and parameters.
    """
    if parameters is None:
        parameters = DEFAULT_PARAMETERS
    if providers is None:
        providers = [Provider.MONTHLY]

    def calculate(
        start: int, end: int, max_missing: Optional[int] = max_missing
    ) -> TimeSeries:
        ts = monthly(
            station,
            parse_year(start),
            parse_year(end, True),
            parameters=parameters,
            providers=providers,
            model=model,
        )
        allowed = (
            max(MIN_MISSING, (end - start + 1) // 5)
            if max_missing is None
            else max_missing
        )
        return _aggregate(ts, start, end, parameters, allowed)

    default_start, default_end = PERIODS[0]
    if start is None and end is None:
        latest = find_latest(
            calculate,
            parameters,
            # More missing years lead to later periods, but not at the cost of
            # temperature or precipitation
            strict=(
                (lambda start, end: calculate(start, end, MIN_MISSING))
                if max_missing is None
                else None
            ),
        )
        if latest is not None:
            return latest

    return calculate(
        default_start if start is None else start,
        default_end if end is None else end,
    )


def _prefer_observations(
    df: pd.DataFrame, years: int, max_missing: int
) -> pd.DataFrame:
    """
    Remove the model data of each station and parameter with enough observations

    There are enough if no calendar month lacks more than ``max_missing`` or a
    fifth of the years. Otherwise, all data is kept, for all months alike.
    Absolute extremes keep all data: they aren't averages, and a month with only
    a few hours of model data may have a record.
    """
    df = df.copy()
    required = max(years - max_missing, ceil(0.8 * years))
    for source in [col for col in df.columns if col.endswith("_source")]:
        col = source.removesuffix("_source")
        if col in EXTREMES:
            continue
        model = provider_service.model_mask(pd.Index(df[source].fillna("")))
        if not model.any():
            continue
        months = (
            df[col]
            .mask(model)
            .groupby([df.index.get_level_values("station"), df["month"]])
        ).count()
        enough = (
            months.unstack(fill_value=0)
            .reindex(columns=range(1, 13), fill_value=0)
            .ge(required)
            .all(axis=1)
        )
        stations = df.index.get_level_values("station")
        drop = model & stations.isin(enough.index[enough])
        df.loc[drop, [col, source]] = None
    return df


def _aggregate(
    ts: TimeSeries,
    start: int,
    end: int,
    parameters: List[Parameter],
    max_missing: int,
) -> TimeSeries:
    """
    Calculate climate normals from the monthly data between two years
    """
    df = ts.fetch(sources=True)

    # Process data if available
    if df is not None and not df.empty:
        # Add station level if only a single station is provided
        if not ts._multi_station:
            df = pd.concat(
                [df],
                keys=[ts.stations.index.get_level_values("id")[0]],
                names=["station"],
            )

        # Extract month from time index
        df["month"] = df.index.get_level_values("time").month

        df = _prefer_observations(df, end - start + 1, max_missing)

        # Aggregate the monthly values of each station and calendar month
        # with vectorized groupby reductions (and a single pass for the
        # sources)
        grouped = df.groupby(["station", "month"])
        years = end - start + 1
        columns = [col for col in df.columns if col != "month"]
        source_cols = [col for col in columns if col.endswith("_source")]
        sources = (
            aggregate_sources_by(df, ["station", "month"], source_cols)
            if source_cols
            else None
        )
        aggregated = {}
        for col in columns:
            if col.endswith("_source"):
                aggregated[col] = sources[col]  # type: ignore[index]
            elif col == "txmx":
                # For temperature maximum, use max function
                aggregated[col] = grouped[col].max()
            elif col == "txmn":
                # For temperature minimum, use min function
                aggregated[col] = grouped[col].min()
            else:
                # For data columns, use the mean of the monthly values, unless
                # more than max_missing of them are missing
                missing = years - grouped[col].count()
                aggregated[col] = grouped[col].mean().where(missing <= max_missing)
        df = pd.DataFrame(aggregated, columns=pd.Index(columns))
        df = df.rename_axis(index={"month": "time"})

        df = reshape_aggregated(df, parameters, Granularity.NORMALS)
    else:
        df = None

    # Return the final TimeSeries object
    return TimeSeries(
        granularity=Granularity.NORMALS,
        stations=ts.stations,
        df=df,
        start=ts.start,
        end=ts.end,
        multi_station=ts._multi_station,
    )
