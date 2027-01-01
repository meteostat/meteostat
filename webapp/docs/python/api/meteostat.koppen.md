---
title: meteostat.koppen | API Reference | Python Library
sidebar_label: ms.koppen
sidebar_position: 3.3
---

# meteostat.koppen

Get the Köppen–Geiger climate class from climate normals.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/koppen.py)

Uses the criteria of [Peel et al. (2007)](https://doi.org/10.5194/hess-11-1633-2007), which separate temperate and continental climates at 0 °C.

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `normals` | Climate normals of a single weather station or location with temperature and precipitation | [`TimeSeries`](./meteostat.TimeSeries.md) | Required |

## Returns

`str` or `None`

The climate class, e.g. `Cfb`, or `None` if a month has no temperature or precipitation normal.

## Example

```python
import meteostat as ms

# highlight-next-line
print(ms.koppen(ms.normals('10637')))  # Cfb
```
