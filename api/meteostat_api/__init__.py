"""
Meteostat API

RESTful JSON API and MCP server for historical weather and climate data,
based on the Meteostat Python library.

The code is licensed under the MIT license.
"""

from meteostat_api.app import create_app
from meteostat_api.version import VERSION as __version__

__all__ = ["create_app", "__version__"]
