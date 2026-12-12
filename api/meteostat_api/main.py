"""
ASGI entry point: ``uvicorn meteostat_api.main:app``
"""

from meteostat_api import create_app

app = create_app()
