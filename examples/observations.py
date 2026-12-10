"""
Real-Time Observations Example
===============================
This example demonstrates how to get raw real-time observations
at a weather station.
"""

import meteostat as ms

obs = ms.observations(
    "10637",  # Frankfurt Airport
    timezone="Europe/Berlin",
)
df = obs.fetch()

print(df)
