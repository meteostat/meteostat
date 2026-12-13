"""
Package version
"""

from importlib.metadata import PackageNotFoundError, version

try:
    VERSION = version("meteostat-api")
except PackageNotFoundError:  # pragma: no cover
    VERSION = "0.0.0"
