"""
Inventory Module

Provides the inventory() function and the Inventory class for working with
weather station data inventories.
"""

from datetime import date, datetime
from io import BytesIO
from typing import Any, List, Optional

import pandas as pd

from meteostat.api.config import config
from meteostat.core.cache import cache_service
from meteostat.core.logger import logger
from meteostat.core.network import network_service
from meteostat.enumerations import Parameter, Provider

INDEX = ["station", "provider", "parameter"]


def _to_date(value: Any) -> Optional[date]:
    """
    Convert an inventory date (ISO string or timestamp) to a date
    """
    if value is None or pd.isna(value):
        return None
    if isinstance(value, str):
        return datetime.strptime(value, "%Y-%m-%d").date()
    return pd.Timestamp(value).date()


class Inventory:
    """
    A weather station's data inventory
    """

    df: Optional[pd.DataFrame] = None

    def __init__(self, df: Optional[pd.DataFrame] = None) -> None:
        if df is not None and not df.empty:
            self.df = df

    @property
    def start(self) -> Optional[date]:
        """
        Get the earliest start date from the inventory
        """
        return _to_date(self.df["start"].min()) if self.df is not None else None

    @property
    def end(self) -> Optional[date]:
        """
        Get the latest end date from the inventory
        """
        return _to_date(self.df["end"].max()) if self.df is not None else None

    @property
    def parameters(self) -> List[Parameter]:
        """
        Get the list of available parameters from the inventory
        """
        if self.df is None:
            return []

        return [
            Parameter[parameter.upper()]
            for parameter in self.df.index.get_level_values("parameter").unique()
        ]


@cache_service.cache(lambda *_, **__: config.inventory_parquet_ttl, "pickle")
def _read_parquet(url: str) -> pd.DataFrame:
    """
    Download and parse the inventory Parquet file
    """
    logger.info("Downloading inventory Parquet file from '%s'", url)

    response = network_service.get(url)
    response.raise_for_status()

    df = pd.read_parquet(BytesIO(response.content), engine="pyarrow")

    df["start"] = pd.to_datetime(df["start"])
    df["end"] = pd.to_datetime(df["end"])

    return df.set_index(INDEX).sort_index()


def inventory(
    station: Optional[str | List[str]] = None,
    providers: Optional[List[Provider | str]] = None,
    cache: bool = True,
) -> Inventory:
    """
    Get the data inventory of weather stations

    The inventory is read from the Meteostat inventory Parquet file
    (``config.inventory_parquet_endpoint``), which is cached locally.

    Parameters
    ----------
    station : str or list of str, optional
        One or more Meteostat station IDs. Defaults to all stations.
    providers : list of Provider, optional
        Only include these providers (default: all)
    cache : bool, optional
        Use the local cache for this call. Defaults to True. The cache is
        never used if ``config.cache_enable`` is False.

    Returns
    -------
    Inventory
        The inventory. Its DataFrame (``.df``) is indexed by station,
        provider and parameter and has the columns start, end and
        completeness (in percent).
    """
    with cache_service.enabled(cache):
        df = _read_parquet(config.inventory_parquet_endpoint)

    mask = pd.Series(True, index=df.index)

    if station is not None:
        stations = [station] if isinstance(station, str) else list(station)
        mask &= df.index.get_level_values("station").isin(stations)

    if providers:
        mask &= df.index.get_level_values("provider").isin(
            [str(provider) for provider in providers]
        )

    return Inventory(df.loc[mask.to_numpy()].copy())
