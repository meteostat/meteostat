---
title: Climate Analysis | Python Library
sidebar_label: Climate Analysis
sidebar_position: 3.5
---

# Climate Analysis

Meteostat comes with functions for the most common questions about the climate of a place: what's normal, how unusual was a month, and how does the climate change?

## 🌡️ Climate Normals & Climate Class {#normals}

[`ms.normals`](./api/meteostat.normals.md) returns the [climate normals](./normals.md) of a period. Without a period, it's the latest one with enough data, which also works for stations which closed long ago:

```python
import meteostat as ms

normals = ms.normals('10637')

print(ms.koppen(normals))  # Cfb
```

## 📊 Anomalies {#anomalies}

[`ms.anomalies`](./api/meteostat.anomalies.md) compares hourly, daily, monthly or annual data with climate normals:

```python
from datetime import date

ts = ms.monthly('10637', date(2024, 1, 1), date(2024, 12, 31))
df = ms.anomalies(ts, normals)

print(df[['temp', 'temp_normal', 'temp_anomaly']])
```

## 📈 Trends {#trends}

[`ms.trend`](./api/meteostat.trend.md) calculates the linear trend of [annual data](./timeseries/annual.md) and whether it's significant:

```python
trend = ms.trend(ms.annual('10637', 1970))

print(f'{trend.slope:+.2f} °C per decade')
```

Don't use interpolated data for trends: which stations contribute to it changes over time. Use a [nearby station](./api/meteostat.nearby.md) with a long record instead.
