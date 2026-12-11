"""
Sub-Hourly Data Example
=======================
This example demonstrates how to get sub-hourly real-time observations
at a weather station.
"""

from datetime import datetime, timedelta

import meteostat as ms

now = datetime.now()

ts = ms.subhourly(
    "10637",  # Frankfurt Airport
    now - timedelta(days=1),
    now,
    timezone="Europe/Berlin",
    providers=[ms.Provider.OBSERVATIONS, ms.Provider.METAR_CYCLE],
)
df = ts.fetch()

print(df)
