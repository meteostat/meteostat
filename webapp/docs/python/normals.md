---
title: Climate Normals | Python Library
sidebar_label: Climate Normals
sidebar_position: 3
---

# Climate Normals

Climate normals represent the average meteorological conditions, typically over a 30-year period. They are commonly used as a reference to compare current weather conditions against long-term averages. Climate normals are based on [monthly weather data](timeseries/monthly.md) and can be requested for any period.

## 🚀 Example {#example}

Let's fetch climate normals for Frankfurt, Germany for the current WMO reference period, 1991–2020:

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

## 📅 Default Period {#period}

Without `start` and `end`, `ms.normals` uses the latest reference period with enough data. It starts with 1991–2020 and goes back in steps of ten years, down to 1881–1910, until there are temperature normals for all months. Precipitation decides if a period has no temperature normals, and the first requested parameter with normals if you request neither of them. A gap in another parameter doesn't lead to an earlier period, with one exception: if the period lacks temperature or precipitation normals, it's the latest one with both (or else with temperature), but none before the period which allowing only three missing years leads to. If there's no such period, it uses the latest one with some normals.

```python
ts = ms.normals('10637')

print(ts.start.year, ts.end.year)  # 1991 2020
```

A month has normals if at least 80 % of the years have a value, i.e. 24 of 30. Use `max_missing` to change how many years may be missing. By default, short periods may always lack three years. Long periods may lack more years, e.g. 12 of 60, also in a row: if the last ones are missing, the normals are usually a bit too cold. Pass a lower `max_missing` if that matters.

If you request several stations, the period is the same for all of them, and one station with enough data is sufficient. Pass `start` and `end` if you need a certain period. If only one of them is given, the other one defaults to 1991 or 2020.

## 🛰 Model Data {#model-data}

Normals are based on observations wherever there are enough of them. Only if a parameter lacks more than a fifth of the years in a period (or more than `max_missing`), `ms.normals` also uses model data, such as reanalysis, for that parameter and station. The absolute extremes `txmn` and `txmx` always include it. If that isn't enough either, the default period is an earlier one.

Pass `model=False` to never use model data. The sources of each value are available with `ts.fetch(sources=True)`.

## 🌥 Default Parameters {#default-parameters}

The default parameters for normals data requests are [listed here](/parameters?g=normals&d=1).

## 🔍 API {#api}

[`meteostat.normals`](./api/meteostat.normals.md)
