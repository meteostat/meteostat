---
title: meteostat.dew_point | API Reference | Python Library
sidebar_label: ms.dew_point
sidebar_position: 11.5
---

# meteostat.dew_point

Calculate the dew point from air temperature and relative humidity.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/dew_point.py)

Uses the Magnus formula with the coefficients of Alduchov and Eskridge (1996).

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `temp` | Air temperature in °C | [`Series`](https://pandas.pydata.org/docs/reference/api/pandas.Series.html), `float` | Required |
| `rhum` | Relative humidity in percent | [`Series`](https://pandas.pydata.org/docs/reference/api/pandas.Series.html), `float` | Required |

## Returns

[`Series`](https://pandas.pydata.org/docs/reference/api/pandas.Series.html) or `float`

The dew point in °C. It's missing (`NaN`) where one of the values is missing or the relative humidity isn't positive.

## Example

```python
from datetime import datetime
import meteostat as ms

df = ms.hourly('10637', datetime(2024, 7, 1), datetime(2024, 7, 1, 23)).fetch()

# highlight-next-line
df['dwpt'] = ms.dew_point(df['temp'], df['rhum'])

print(df[['temp', 'rhum', 'dwpt']])
```
