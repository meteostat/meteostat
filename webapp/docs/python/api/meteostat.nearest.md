---
title: meteostat.nearest | API Reference | Python Library
sidebar_label: ms.nearest
sidebar_position: 14.5
---

# meteostat.nearest

Get data of the nearest weather stations which have data for a query.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/nearest.py)

Many weather stations lack data for a certain period or parameter. This function goes through the stations in the given order until `limit` of them have at least one value. It only loads as many stations as are still missing. Climate normals only count if a parameter has them for all months, unless there are no such stations. A station's normals of a parameter are left out if they are incomplete, but those of another station are not.

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `fetch` | Function which returns the time series of a list of station IDs | `Callable[[List[str]], TimeSeries]` | Required |
| `stations` | The candidates, closest first: the result of [`ms.nearby`](./meteostat.nearby.md) or a list of station IDs | [`DataFrame`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html), `List[str]` | Required |
| `limit` | Maximum number of stations with data. More than 10 require `ms.config.block_large_requests = False` | `int` | `10` |

## Returns

[`TimeSeries`](./meteostat.TimeSeries.md) or `None`

The time series of the stations which have data, or `None` if there are none. Its `stations` property lists these stations.

## Example

```python
from datetime import date
import meteostat as ms

POINT = ms.Point(50.1155, 8.6842, 113)  # Frankfurt, Germany
START = date(1950, 1, 1)
END = date(1950, 12, 31)

# Get the data of the ten nearest stations which have any
# highlight-next-line
ts = ms.nearest(lambda ids: ms.daily(ids, START, END), ms.nearby(POINT, radius=100000))

# Interpolate it
if ts is not None:
    print(ms.interpolate(ts, POINT).fetch())
```
