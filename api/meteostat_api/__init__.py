"""
Meteostat API

RESTful JSON API for historical weather and climate data, based on the
Meteostat Python library.

The code is licensed under the MIT license.
"""

from importlib.metadata import PackageNotFoundError, version

from meteostat_api.app import create_app

try:
    __version__ = version("meteostat-api")
except PackageNotFoundError:  # pragma: no cover
    __version__ = "0.0.0"

__all__ = ["create_app", "__version__"]
