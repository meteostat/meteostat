---
title: meteostat.interpolate | API Reference | Python Library
sidebar_label: ms.interpolate
sidebar_position: 10
---

# meteostat.interpolate

Estimate weather data at a specific geographical point based on nearby weather stations.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/interpolate.py)

## Parameters

| Parameter          | Description                                                                                                                                                                                                            | Data Type                                 | Default Value |
| ------------------ | ---------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------- | ------------- |
| `ts`               | A [`TimeSeries`](./meteostat.TimeSeries.md) object containing weather data from nearby stations.                                                                                                                       | [`TimeSeries`](./meteostat.TimeSeries.md) | Required      |
| `point`            | Geographical point specifying latitude, longitude, and elevation.                                                                                                                                                      | [`Point`](./meteostat.Point.md)           | Required      |
| `elevation_weight` | Weight of the elevation difference in the effective distance: `sqrt(distance² + (elevation difference × elevation_weight)²)`.                                                                                          | `float`                                   | `300`         |
| `power`            | Power of the distance weights `1 / d^power` (higher = more weight to closer stations).                                                                                                                                 | `float`                                   | `1.5`         |
| `lapse_rate`       | Lapse rate in °C per 1000 meters for the adjustment of temperatures, applied if the point has an elevation. If `None`, no adjustment will be applied.                                                                  | `float` or `None`                         | `6.5`         |
| `model_weight`     | Factor of the weights of model data (forecasts and reanalyses) relative to observations, between 0 and 1. With `1`, model data counts like observations; with `0`, it's only used where no station has an observation. | `float`                                   | `0.5`         |

Precipitation (`prcp`) and snow depth (`snwd`) are interpolated conditionally and wind direction (`wdir`) as an average of wind vectors, weighted by wind speed. A station at the exact location of the point is used as it is, wherever it has data.

:::warning[Deprecated]
`distance_threshold`, `elevation_threshold` and `lapse_rate_threshold` are deprecated and will be removed in Meteostat 3. Passing them raises a `DeprecationWarning`. They still work as before: with `distance_threshold` (meters) and `elevation_threshold` (meters), the nearest station's values are used directly if it is within both (`None`: no limit), and with `lapse_rate_threshold` (meters), temperatures are only adjusted if at least one station's elevation differs from the point's by that much.
:::

See [Interpolation](../interpolation/overview.md#how-it-works) for the methods and [Interpolation Benchmarks](../interpolation/benchmarks.md) for the accuracy of the defaults and options.

## Returns

[`TimeSeries`](./meteostat.TimeSeries.md)

Time series object with interpolated weather data for the specified point.

## Example

```python
from datetime import date
import meteostat as ms

# Specify location and time range
POINT = ms.Point(50.1155, 8.6842, 113)  # Coordinates with elevation
START = date(2018, 1, 1)
END = date(2018, 12, 31)

# Get the nearest ten weather stations within 100 km
stations = ms.nearby(POINT, radius=100000, limit=10)

# Get daily data and perform interpolation
ts = ms.daily(stations, START, END)
# highlight-next-line
df = ms.interpolate(ts, POINT).fetch()

print(df)
```
