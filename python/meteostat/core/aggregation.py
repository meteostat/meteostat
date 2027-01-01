"""
Aggregation

Shared by the granularities which are aggregated from monthly data (annual
data and climate normals).
"""

from typing import List

import pandas as pd

from meteostat.core.schema import schema_service
from meteostat.enumerations import Granularity, Parameter
from meteostat.utils.data import reshape_by_source

# How monthly values are aggregated to a year (default: mean)
AGGREGATIONS: dict[str, str] = {
    Parameter.TXMN: "min",
    Parameter.TXMX: "max",
    Parameter.PRCP: "sum",
    Parameter.TSUN: "sum",
}


def reshape_aggregated(
    df: pd.DataFrame, parameters: List[Parameter], granularity: Granularity
) -> pd.DataFrame:
    """
    Format aggregated values and move their sources to the index

    Expects one row per station and time, with a value and a source column
    per parameter. Returns a DataFrame indexed by station, time and source,
    as used by TimeSeries.
    """
    # Format only the parameter columns, not their sources
    param_cols = [str(param) for param in parameters if str(param) in df.columns]
    source_cols = [col for col in df.columns if col.endswith("_source")]
    if param_cols:
        formatted = schema_service.format(df[param_cols], granularity)
        df = pd.concat([formatted, df[source_cols]], axis=1)

    # Reshape data by source for each station
    fragments = [
        pd.concat([reshape_by_source(df.loc[s])], keys=[s], names=["station"])
        for s in df.index.get_level_values("station").unique()
    ]

    return pd.concat(fragments)
