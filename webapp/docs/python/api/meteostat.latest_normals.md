---
title: meteostat.latest_normals | API Reference | Python Library
sidebar_label: ms.latest_normals
sidebar_position: 3.1
---

# meteostat.latest_normals

Get climate normals of the latest reference period with enough data.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/latest_normals.py)

Weather stations which closed or opened within the current reference period (1991–2020) often have climate normals of an earlier one. This function goes back in steps of ten years, down to 1881–1910, until there are normals of temperature or precipitation (of any parameter if neither is requested).

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `fetch` | Function which returns the climate normals between two years | `Callable[[int, int], TimeSeries]` | Required |

## Returns

[`TimeSeries`](./meteostat.TimeSeries.md) or `None`

The climate normals, or `None` if there are none for any period. `start` and `end` are the limits of the period.

## Example

```python
import meteostat as ms

# highlight-next-line
ts = ms.latest_normals(lambda start, end: ms.normals('10637', start, end))

if ts is not None:
    print(ts.start.year, ts.end.year)
    print(ts.fetch())
```
