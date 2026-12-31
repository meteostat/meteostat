"""
█▀▄▀█ █▀▀ ▀█▀ █▀▀ █▀█ █▀ ▀█▀ ▄▀█ ▀█▀
█░▀░█ ██▄ ░█░ ██▄ █▄█ ▄█ ░█░ █▀█ ░█░

A Python library for accessing open weather and climate data.

Meteorological data provided by Meteostat (https://meteostat.net/)
under the terms of the Creative Commons Attribution 4.0 International
License.

The code is licensed under the MIT license.
"""

from importlib.metadata import PackageNotFoundError, version

__appname__ = "meteostat"

try:
    __version__ = version("meteostat")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "2.5.0"

from meteostat.api.annual import annual
from meteostat.api.anomalies import anomalies
from meteostat.api.daily import daily
from meteostat.api.dew_point import dew_point
from meteostat.api.hourly import hourly
from meteostat.api.interpolate import interpolate
from meteostat.api.inventory import Inventory, inventory
from meteostat.api.koppen import koppen
from meteostat.api.latest_normals import latest_normals
from meteostat.api.merge import merge
from meteostat.api.monthly import monthly
from meteostat.api.nearby import nearby
from meteostat.api.nearest import nearest
from meteostat.api.normals import normals
from meteostat.api.point import Point
from meteostat.api.reference_station import reference_station
from meteostat.api.station import station
from meteostat.api.stations import stations
from meteostat.api.timeseries import TimeSeries
from meteostat.api.trend import Trend, trend
from meteostat.core.cache import purge
from meteostat.api.config import config
from meteostat.enumerations import Granularity, Parameter, Provider, UnitSystem
from meteostat.interpolation.lapserate import lapse_rate
from meteostat.typing import Station, License

# Export public API
__all__ = [
    "annual",
    "anomalies",
    "config",
    "daily",
    "dew_point",
    "hourly",
    "Granularity",
    "interpolate",
    "Inventory",
    "inventory",
    "koppen",
    "lapse_rate",
    "latest_normals",
    "License",
    "merge",
    "monthly",
    "nearby",
    "nearest",
    "normals",
    "Parameter",
    "Point",
    "Provider",
    "purge",
    "reference_station",
    "Station",
    "station",
    "stations",
    "TimeSeries",
    "Trend",
    "trend",
    "UnitSystem",
]
