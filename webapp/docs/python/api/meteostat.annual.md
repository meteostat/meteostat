---
title: meteostat.annual | API Reference | Python Library
sidebar_label: ms.annual
sidebar_position: 2.5
---

# meteostat.annual

Get annual weather data for a specific station or location.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/annual.py)

Annual data is aggregated from [monthly data](./meteostat.monthly.md). See [Annual Weather](../timeseries/annual.md) for details.

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `station`    | Weather station(s) or geographical point(s). | `str`, [`Station`](./meteostat.Station.md), [`Point`](./meteostat.Point.md), `List[str]`, [`List[Station]`](./meteostat.Station.md), [`List[Point]`](./meteostat.Point.md), [`DataFrame`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html) | Required                                        |
| `start` | First year of the desired period. | `int` or `None` | `None` |
| `end` | Last year of the desired period (inclusive). | `int` or `None` | `None` |
| `parameters` | Requested meteorological parameters. | [`List[Parameter]`](./meteostat.Parameter.md) | [Default parameters of monthly data](/parameters?g=monthly&d=1) |
| `providers` | Requested (monthly) data providers. | [`List[Provider]`](./meteostat.Provider.md) | `[Provider.MONTHLY]` |
| `model` | Include model data, i.e. data of forecast or (re)analysis grade such as DWD MOSMIX or ERA5, whether it comes from a provider directly or from Meteostat's merged data. | `bool` or `None` | `None` ([`config.include_model_data`](./meteostat.config.md#properties)) |

## Returns

[`TimeSeries`](./meteostat.TimeSeries.md)

## Example

```python
# Import Meteostat library
import meteostat as ms

# Get annual data
# highlight-next-line
ts = ms.annual(ms.Station(id='10637'), 2000, 2018)
df = ts.fetch()

# Print DataFrame
print(df)
```
