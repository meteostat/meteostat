---
title: meteostat.trend | API Reference | Python Library
sidebar_label: ms.trend
sidebar_position: 3.4
---

# meteostat.trend

Calculate the linear trend of annual data.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/trend.py)

Uses the method of least squares. As consecutive years aren't independent, the significance is based on an effective number of years which is reduced by the autocorrelation of the residuals ([Santer et al., 2000](https://doi.org/10.1029/1999JD901105)). The test aims at 95 %, but is less strict for short records with a strong autocorrelation. A few isolated years long before the actual record are ignored.

:::warning
Trends are only meaningful for a single weather station: which stations contribute to interpolated data changes over time. Use [`ms.reference_station`](./meteostat.reference_station.md) to find a station with a long record.
:::

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `ts` | [Annual data](./meteostat.annual.md) of a single weather station | [`TimeSeries`](./meteostat.TimeSeries.md) | Required |
| `parameter` | The meteorological parameter | [`Parameter`](./meteostat.Parameter.md), `str` | `Parameter.TEMP` |

## Returns

`Trend` or `None`

`None` if there are less than 30 years with data. A `Trend` has the following properties:

| Property | Description | Data Type |
| --- | --- | --- |
| `start`, `end` | First and last year | `int` |
| `slope` | Change per decade | `float` |
| `start_value`, `end_value` | Values of the trend line in the first and last year | `float` |
| `change` | Change between the first and last year | `float` |
| `significant` | Whether the trend is distinguishable from random variations (about 95 %) | `bool` |

## Example

```python
import meteostat as ms

# highlight-next-line
trend = ms.trend(ms.annual('10637', 1970))

if trend is not None:
    print(f'{trend.slope:+.2f} °C per decade since {trend.start}')
```
