---
title: meteostat.reference_station | API Reference | Python Library
sidebar_label: ms.reference_station
sidebar_position: 14.7
---

# meteostat.reference_station

Find a weather station with a long record for comparisons over time.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/reference_station.py)

Interpolated data is accurate for a day or an average, but which stations contribute to it changes over the decades. In a long series, such changes look like warming or cooling. Trends, records and other comparisons over time should therefore use the data of a single weather station.

The station has at least 30 years of measured temperatures, covers the current reference period (1991–2020) and is still active. Its elevation differs by at most 500 m from the point's. Of several stations, those with a longer record are preferred, up to 80 years. Distance counts as well: 2 km make up for a year of data, and 100 m of elevation difference count as 10 km.

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `point` | The location, ideally with an elevation | [`Point`](./meteostat.Point.md) | Required |
| `radius` | Maximum distance in meters | `int` | `100000` (100 km) |
| `exclude` | ID of a station which isn't an option, e.g. to find an alternative for a station with a short record | `str` or `None` | `None` |

## Returns

[`Station`](./meteostat.Station.md) or `None`

## Example

```python
import meteostat as ms

POINT = ms.Point(50.1155, 8.6842, 113)  # Frankfurt, Germany

# highlight-next-line
station = ms.reference_station(POINT)

if station is not None:
    print(station.name, ms.trend(ms.annual(station)))
```
