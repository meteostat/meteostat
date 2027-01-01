---
title: Hourly Weather | Time Series | Python Library
sidebar_label: Hourly Weather
sidebar_position: 1
---

# Hourly Weather

If you want to investigate the weather on a particular day or a short period of time, hourly time series data is a great choice.

## 🚀 Example {#example}

Let's fetch some hourly data for Atlanta, USA from January 1 to December 31, 2018:

```python
# Import Meteostat library and dependencies
from datetime import datetime
import meteostat as ms

# Set time period
start = datetime(2018, 1, 1)
end = datetime(2018, 12, 31, 23, 59)

# Get hourly data
ts = ms.hourly(ms.Station(id='72219'), start, end)
df = ts.fetch()

# Print DataFrame
print(df)
```

This is the output you would get:

```
                     temp  rhum  prcp  snwd  wdir  wspd  wpgt    pres  tsun  cldc  coco
time
2018-01-01 00:00:00   0.6    63  <NA>  <NA>   340  18.4  <NA>  1024.6  <NA>     6  <NA>
2018-01-01 01:00:00  -1.1    66   0.0  <NA>   320  16.6  <NA>  1025.4  <NA>  <NA>  <NA>
2018-01-01 02:00:00  -1.1    53   0.0  <NA>   330  22.3  <NA>  1025.8  <NA>  <NA>  <NA>
2018-01-01 03:00:00  -1.1    51   0.0  <NA>   330  25.9  <NA>  1025.6  <NA>  <NA>  <NA>
2018-01-01 04:00:00  -1.7    51   0.0  <NA>   340  18.4  <NA>  1026.1  <NA>  <NA>  <NA>
...                   ...   ...   ...   ...   ...   ...   ...     ...   ...   ...   ...
2018-12-31 19:00:00  20.0    84   0.0  <NA>   200  18.4  <NA>  1016.5  <NA>  <NA>     4
2018-12-31 20:00:00  21.1    76   0.0  <NA>   190  22.3  <NA>  1015.8  <NA>  <NA>     4
2018-12-31 21:00:00  21.1    73   0.0  <NA>   180  27.7  <NA>  1014.7  <NA>  <NA>     4
2018-12-31 22:00:00  21.1    68   0.0  <NA>   190  27.7  <NA>  1015.7  <NA>  <NA>     7
2018-12-31 23:00:00  20.0    73   0.0  <NA>   180  20.5  <NA>  1015.6  <NA>  <NA>     7

[8760 rows x 11 columns]
```

## ⏱️ Real-Time Data {#real-time}

To fill the latest hours, `ms.hourly` also uses Meteostat's real-time observations (`Provider.OBSERVATIONS`) by
default. They cover the last few days and are updated every few minutes. These are raw reports which haven't been
validated yet: for the same source and time, Meteostat's hourly data takes precedence.

```python
from datetime import datetime, timedelta, timezone
import meteostat as ms

# The last 24 hours (UTC)
end = datetime.now(timezone.utc).replace(tzinfo=None)
start = end - timedelta(hours=24)

df = ms.hourly('10637', start, end).fetch()
print(df)
```

## 🌥 Default Parameters {#default-parameters}

The default parameters for hourly data requests are [listed here](/parameters?g=hourly&d=1).

## 💧 Dew Point {#dew-point}

The dew point (`dwpt`) is only included on request. Meteostat calculates it from the temperature and relative humidity of the same row, which can come from different sources:

```python
from datetime import datetime
import meteostat as ms

df = ms.hourly(
    '10637',
    datetime(2024, 7, 1),
    datetime(2024, 7, 1, 23),
    parameters=[ms.Parameter.TEMP, ms.Parameter.RHUM, ms.Parameter.DWPT]
).fetch()
print(df)
```

If you [interpolate](../interpolation/overview.md) data, request all three parameters like this: the dew point of the location is then calculated from its interpolated temperature and humidity, and is never above the temperature.

## 🔍 API {#api}

[`meteostat.hourly`](../api/meteostat.hourly.md)
