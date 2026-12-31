"""
Climate Normals

Access climate normals data for one or multiple weather stations.
"""

from typing import List, Optional

import pandas as pd

from meteostat.enumerations import Parameter, Provider, Granularity
from meteostat.core.aggregation import reshape_aggregated
from meteostat.core.normals import PERIODS, find_latest
from meteostat.api.monthly import DEFAULT_PARAMETERS, monthly
from meteostat.api.timeseries import TimeSeries
from meteostat.typing import Station
from meteostat.api.point import Point
from meteostat.utils.data import aggregate_sources_by
from meteostat.utils.parsers import parse_time, parse_year


def normals(
    station: str | Station | Point | List[str | Station | Point] | pd.DataFrame,
    start: Optional[int] = None,
    end: Optional[int] = None,
    parameters: Optional[List[Parameter]] = None,
    providers: Optional[List[Provider]] = None,
    max_missing: int = 3,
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
        1881-1910). The period is the same for all stations. Defaults to 1991
        if only ``end`` is given.
    end : int, optional
        End year for the data query. Defaults to 2020 if only ``start`` is
        given.
    parameters : List[Parameter], optional
        List of parameters to include in the data query. Defaults to a set of common parameters.
    providers : List[Provider], optional
        List of data providers to use for the query. Defaults to the monthly provider.
    max_missing : int, optional
        Maximum number of years without a value for a calendar month and parameter
        allowed when calculating the mean. Defaults to 3.
    model : bool, optional
        Include model, forecast and reanalysis data (e.g. DWD MOSMIX, ERA5),
        whether it comes from a provider directly or from Meteostat's
        merged data. Defaults to ``config.include_model_data``.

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

    def fetch(start: int, end: int) -> tuple[TimeSeries, Optional[pd.DataFrame]]:
        ts = monthly(
            station,
            parse_year(start),
            parse_year(end, True),
            parameters=parameters,
            providers=providers,
            model=model,
        )
        return ts, ts.fetch(sources=True)

    def calculate(
        data: tuple[TimeSeries, Optional[pd.DataFrame]], start: int, end: int
    ) -> TimeSeries:
        return _aggregate(*data, start, end, parameters, max_missing)

    default_start, default_end = PERIODS[0]
    if start is not None or end is not None:
        start = default_start if start is None else start
        end = default_end if end is None else end
        return calculate(fetch(start, end), start, end)

    current = calculate(fetch(*PERIODS[0]), *PERIODS[0])
    earlier: Optional[tuple[TimeSeries, Optional[pd.DataFrame]]] = None

    def period(start: int, end: int) -> TimeSeries:
        nonlocal earlier
        if (start, end) == PERIODS[0]:
            return current
        # Load the data of all earlier periods at once
        if earlier is None:
            earlier = fetch(PERIODS[-1][0], PERIODS[1][1])
        return calculate(earlier, start, end)

    latest = find_latest(period)
    if latest is None or latest.start is None or latest.end is None:
        return current
    if latest is current:
        return current
    years = (latest.start.year, latest.end.year)
    return calculate(fetch(*years), *years)


def _aggregate(
    ts: TimeSeries,
    df: Optional[pd.DataFrame],
    start: int,
    end: int,
    parameters: List[Parameter],
    max_missing: int,
) -> TimeSeries:
    """
    Calculate the climate normals of a period from monthly data
    """
    if df is not None:
        years_of = pd.Series(df.index.get_level_values("time")).dt.year
        df = df[years_of.between(start, end).to_numpy()].copy()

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
        start=parse_time(parse_year(start)),
        end=parse_time(parse_year(end, True), is_end=True),
        multi_station=ts._multi_station,
    )
