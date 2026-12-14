---
title: Climate Normals | Python Library
sidebar_label: Climate Normals
sidebar_position: 3
---

# Climate Normals

Climate normals represent the average meteorological conditions, typically over a 30-year period. They are commonly used as a reference to compare current weather conditions against long-term averages. Climate normals are based on [monthly weather data](timeseries/monthly.md) and can be requested for any period.

## 🚀 Example {#example}

Let's fetch climate normals for Frankfurt, Germany for the current WMO reference period, 1991–2020. This is also the default period, so `ms.normals('10637')` returns the same:

```python
# Import Meteostat library
import meteostat as ms

# Get climate normals data
ts = ms.normals(ms.Station(id='10637'), 1991, 2020)
df = ts.fetch()

# Print DataFrame
print(df)
```

This is the output you would get:

```
      temp  tmin  tmax  txmn  txmx  prcp    pres     tsun
time
1      2.3  -0.5   4.9 -16.8  15.9  44.0  1019.5   3117.0
2      3.1  -0.4   6.6 -16.0  19.1  38.6  1018.5   4754.0
3      6.8   2.2  11.4 -12.0  23.5  38.7  1017.1   8132.0
4     11.1   5.4  16.5  -4.5  29.7  36.6  1014.9  11511.0
5     15.1   9.3  20.4  -1.2  33.2  60.4  1015.8  13116.0
6     18.5  12.8  23.9   4.1  39.3  55.4  1016.3  13648.0
7     20.5  14.8  26.1   6.7  40.1  63.5  1015.7  14081.0
8     20.0  14.4  25.7   5.0  38.7  61.4  1015.9  13519.0
9     15.5  10.6  20.8   2.4  32.8  47.7  1017.1   9906.0
10    10.7   6.7  14.8  -5.0  26.9  50.4  1017.2   6211.0
11     6.1   3.2   8.9  -7.8  22.6  47.3  1016.7   3087.0
12     3.1   0.4   5.5 -16.9  15.3  54.5  1018.7   2407.0
```

## 🌥 Default Parameters {#default-parameters}

The default parameters for normals data requests are [listed here](/parameters?g=normals&d=1).

## 🔍 API {#api}

[`meteostat.normals`](./api/meteostat.normals.md)
