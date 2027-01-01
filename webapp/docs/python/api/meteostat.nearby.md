---
title: meteostat.nearby | API Reference | Python Library
sidebar_label: ms.nearby
sidebar_position: 14
---

# meteostat.nearby

Find weather stations near a geographical point.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/nearby.py)

## Parameters

| Parameter | Description                                          | Data Type                       | Default Value   |
| --------- | ---------------------------------------------------- | ------------------------------- | --------------- |
| `point`   | Geographical point specifying latitude and longitude | [`Point`](./meteostat.Point.md) | Required        |
| `radius`  | Search radius in meters                              | `int`                           | `50000` (50 km) |
| `limit`   | Maximum number of stations to return                 | `int`                           | `100`           |
| `elevation_weight` | Weight of the elevation difference in the order of the stations (see below) | `float` | `0` |

## Returns

[`DataFrame`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html)

The stations within the radius, closest first. It has the same columns as [`ms.stations`](./meteostat.stations.md#returns)
plus `distance`, the distance to the point in meters.

## Elevation

By default, the stations are ordered by their distance only. In the mountains, the closest station can be on a summit while the point is in a valley. With an `elevation_weight`, stations at a similar elevation as the point come first. Use `300` for the same weight as in [`ms.interpolate`](./meteostat.interpolate.md), where 100 m of elevation difference count like 30 km:

```python
stations = ms.nearby(POINT, elevation_weight=300)
```

It requires a point with an elevation. Stations without one come last.

## Example

```python
import meteostat as ms

# Create a geographical point
POINT = ms.Point(50.1155, 8.6842, 113)  # Frankfurt, Germany

# Get nearby weather stations
# highlight-next-line
stations = ms.nearby(POINT, limit=4)

print(stations[['name', 'distance']])
```
