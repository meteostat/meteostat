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

## Returns

[`DataFrame`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html)

The stations within the radius, closest first. It has the same columns as [`ms.stations`](./meteostat.stations.md#returns)
plus `distance`, the distance to the point in meters. The point's elevation is not taken into account.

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
