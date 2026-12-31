---
title: Interpolation | Python Library
sidebar_label: Overview
id: python-interpolation-overview
slug: /python/interpolation
sidebar_position: 1
---

# Interpolation

Meteostat estimates weather data at any geographical point from the data of nearby weather stations. This is useful for locations that don't have a weather station of their own. The interpolation takes the distance, the direction and the elevation difference between the point and the surrounding stations into account.

## 🚀 Example {#example}

```python
from datetime import date
import meteostat as ms

# Specify location and time range
POINT = ms.Point(50.1155, 8.6842, 113)  # Try with your location
START = date(2018, 1, 1)
END = date(2018, 12, 31)

# Get the nearest ten weather stations within 100 km
stations = ms.nearby(POINT, radius=100000, limit=10)

# Get daily data & perform interpolation
ts = ms.daily(stations, START, END)
df = ms.interpolate(ts, POINT).fetch()

print(df)
```

Not every nearby station has data for each period. [`ms.nearest`](../api/meteostat.nearest.md) skips those without any and uses the next ones instead:

```python
ts = ms.nearest(
    lambda ids: ms.daily(ids, START, END),
    ms.nearby(POINT, radius=100000),
    limit=10
)
```

:::tip
Provide the elevation of the point whenever you can. Without it, temperatures aren't adjusted for elevation differences, and elevation differences don't count in the weighting of the stations.
:::

## 🎯 How It Works {#how-it-works}

1. **[Station weighting](./weighting.md):** every value is a weighted average of the nearby stations' values. The weights decrease with distance and elevation difference, and stations in the same direction share their weight (angular distance weighting). Model data has half the weight of observations.
2. **[Lapse rate adjustment](./lapse-rate-adjustment.md):** before the weighting, temperatures are adjusted to the elevation of the point.
3. **[Parameters](./parameters.md):** precipitation and snow depth are interpolated conditionally, wind directions are averaged as wind vectors, and categorical parameters use the nearest station.

## 📊 Accuracy {#accuracy}

With the defaults and up to ten stations within 100 km, the mean absolute error of daily data is 0.91 °C for the mean, 1.42 °C for the minimum and 1.10 °C for the maximum temperature, 1.25 mm for precipitation, 4.3% for relative humidity and 3.5 km/h for wind speed. See [Benchmarks](./benchmarks.md) for how we tested the interpolation and why it works the way it does.

## 🔍 API {#api}

[`meteostat.interpolate`](../api/meteostat.interpolate.md)
