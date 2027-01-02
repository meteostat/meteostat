---
title: meteostat.normals | API Reference | Python Library
sidebar_label: ms.normals
sidebar_position: 3
---

# meteostat.normals

Get climate normals data for a specific station or location.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/normals.py)

## Parameters

| Parameter     | Description                                  | Data Type                                                                                                                                                                                                                                                     | Default Value                                   |
| ------------- | -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------- |
| `station`     | Weather station(s) or geographical point(s). | `str`, [`Station`](./meteostat.Station.md), [`Point`](./meteostat.Point.md), `List[str]`, [`List[Station]`](./meteostat.Station.md), [`List[Point]`](./meteostat.Point.md), [`DataFrame`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html) | Required                                        |
| `start`       | Start year of the desired period.            | `int`                                                                                                                                                                                                                                                         | `None`                                          |
| `end`         | End year of the desired period.              | `int`                                                                                                                                                                                                                                                         | `None`                                          |
| `parameters`  | Requested meteorological parameters.         | [`List[Parameter]`](./meteostat.Parameter.md)                                                                                                                                                                                                                 | [Default parameters](/parameters?g=normals&d=1) |
| `providers`   | Requested data providers.                    | [`List[Provider]`](./meteostat.Provider.md)                                                                                                                                                                                                                   | `[Provider.MONTHLY]`                            |
| `max_missing` | Maximum number of years without a value for a month. By default a fifth of the years (6 of 30), but at least 3. | `int`                                                                                                                                                                                                                                                         | `None`                                          |
| `model` | Include model data, i.e. data of forecast or (re)analysis grade such as DWD MOSMIX or ERA5, whether it comes from a provider directly or from Meteostat's merged data. | `bool` or `None` | `None` ([`config.include_model_data`](./meteostat.config.md#properties)) |

Without `start` and `end`, the latest reference period with enough data is used: 1991–2020 or, e.g. for closed stations, an earlier one. See [Climate Normals](../normals.md#period).

Model data is only used for parameters without enough observations. See [Model Data](../normals.md#model-data).

## Returns

[`TimeSeries`](./meteostat.TimeSeries.md)

## Example

```python
# Import Meteostat library
import meteostat as ms

# Get climate normals data
# highlight-next-line
ts = ms.normals(ms.Station(id='10637'), 1991, 2020)
df = ts.fetch()

# Print DataFrame
print(df)
```
