---
title: Annual Weather | Time Series | Python Library
sidebar_label: Annual Weather
sidebar_position: 4
---

# Annual Weather

Annual time series data shows how the climate changes over decades, e.g. for trends or warming stripes.

## 🚀 Example {#example}

Let's fetch the annual data for Frankfurt, Germany from 2000 to 2018:

```python
# Import Meteostat library
import meteostat as ms

# Get annual data
ts = ms.annual(ms.Station(id='10637'), 2000, 2018)
df = ts.fetch()

# Print DataFrame
print(df)
```

This is the output you would get:

```
            temp  tmin  tmax  txmn  txmx   prcp    pres      tsun
time                                                             
2000-01-01  11.5   7.4  15.6 -11.0  34.1  759.1  1016.1   93534.0
2001-01-01  10.8   6.4  15.0 -13.7  33.8  753.3  1016.5   93617.0
2002-01-01  11.2   6.9  15.6 -16.0  37.5  777.6  1016.4   97110.0
2003-01-01  11.4   6.3  16.6 -12.3  38.7  379.4  1018.3  128256.0
2004-01-01  10.6   6.2  15.0  -7.6  33.6  555.5  1017.1   97944.0
2005-01-01  11.0   6.5  15.5 -12.0  34.0  524.0  1018.1  106212.0
2006-01-01  11.2   6.8  15.6 -10.1  35.8  634.2  1017.5  104346.0
2007-01-01  11.4   6.9  15.8 -10.3  34.4  689.2  1017.2  104910.0
2008-01-01  11.0   6.6  15.4  -8.2  34.0  555.2  1016.4   90414.0
2009-01-01  11.0   6.4  15.4 -16.1  36.4  664.0  1015.4  104598.0
2010-01-01   9.8   5.6  13.9 -14.6  36.4  668.3  1014.2  101628.0
2011-01-01  11.5   6.8  16.2  -8.6  35.0  505.7  1018.4  116616.0
2012-01-01  10.9   6.3  15.4 -16.0  35.7  629.5  1016.9  107646.0
2013-01-01  10.6   6.6  14.5 -10.5  36.7  643.0  1016.4   90900.0
2014-01-01  12.1   7.8  16.4  -7.6  35.2  649.8  1015.1   97758.0
2015-01-01  11.6   6.7  16.2  -5.2  38.8  430.8  1019.0  105498.0
2016-01-01  11.1   6.7  15.5  -7.6  35.5  662.1  1017.4   92016.0
2017-01-01  11.2   6.5  16.0 -12.8  35.0  662.7  1017.8  100344.0
2018-01-01  12.5   7.5  17.5  -9.9  37.0  400.7  1016.2  126948.0
```

## 🧮 Aggregation {#aggregation}

Annual data is aggregated from [monthly data](./monthly.md):

| Parameters | Annual value |
| --- | --- |
| `temp`, `tmin`, `tmax`, `pres` | Mean of the monthly values |
| `txmn`, `txmx` | Lowest or highest value of the year |
| `prcp`, `tsun` | Total of the year |

A year only has a value for a parameter if all twelve months do. The current year is not included until it is over and the data of December is complete, about a week later. Parameters without annual data, such as wind speed, are left out.

## 🌥 Default Parameters {#default-parameters}

Annual data has the same default parameters as [monthly data](/parameters?g=monthly&d=1).

## 🔍 API {#api}

[`meteostat.annual`](../api/meteostat.annual.md)
