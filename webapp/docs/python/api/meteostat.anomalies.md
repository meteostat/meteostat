---
title: meteostat.anomalies | API Reference | Python Library
sidebar_label: ms.anomalies
sidebar_position: 3.2
---

# meteostat.anomalies

Compare a time series with climate normals.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/anomalies.py)

Each value is compared with what is normal for its time of the year:

- **Monthly data** with the normal of the month
- **Annual data** with the mean or total of the twelve normals
- **Hourly and daily data** with a normal which is interpolated between the middles of the months. Totals (precipitation and sunshine duration) are compared with the month's normal divided by its days or hours. Normals don't include the diurnal cycle.

## Parameters

| Parameter | Description | Data Type | Default Value |
| --- | --- | --- | --- |
| `ts` | Hourly, daily, monthly or annual data | [`TimeSeries`](./meteostat.TimeSeries.md) | Required |
| `normals` | Climate normals of the same station(s) or of a single location, e.g. from [`ms.normals`](./meteostat.normals.md) | [`TimeSeries`](./meteostat.TimeSeries.md) | Required |
| `reference` | For interpolated data, see below | [`TimeSeries`](./meteostat.TimeSeries.md) | `None` |

### Interpolated data

Fewer stations have climate normals than data. If data and normals of a location are interpolated from different stations, e.g. in the mountains, the difference between these stations looks like an anomaly. `reference` avoids this: it's data for the same time and location, but interpolated from the stations which the normals are based on. The normals are adjusted by the mean difference between `ts` and `reference`, and those of totals by their ratio if there's about a year of data (at least 90 %). For shorter periods, the normals of totals aren't adjusted, and a warning is logged.

## Returns

[`DataFrame`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html) or `None`

The time series with two additional columns for each parameter which has climate normals: `<parameter>_normal` and `<parameter>_anomaly`, the difference from the normal. Absolute extremes (`txmn` and `txmx`) aren't compared. `None` if there's no data.

## Example

```python
from datetime import date
import meteostat as ms

ts = ms.monthly('10637', date(2024, 1, 1), date(2024, 12, 31))
normals = ms.normals('10637')

# highlight-next-line
df = ms.anomalies(ts, normals)

print(df[['temp', 'temp_normal', 'temp_anomaly']])
```
