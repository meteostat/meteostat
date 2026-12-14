---
title: Nearby Stations | Weather Stations | Python Library
sidebar_label: Nearby Stations
sidebar_position: 2
---

# Nearby Stations

To find weather stations near a specific geographical point, you can use the [`nearby`](../api/meteostat.nearby.md) function. It takes a location (latitude & longitude) and returns the weather stations within a radius, sorted by distance.

## 🚀 Example {#example}

```python
import meteostat as ms

POINT = ms.Point(50.1155, 8.6842, 113)  # Try with your location

# Get nearby weather stations
stations = ms.nearby(POINT, limit=4)

print(stations[['name', 'country', 'region', 'elevation', 'distance']])
```

This is the output you would get:

```
                       name country region  elevation  distance
id
D1424    Frankfurt  Westend      DE     HE        124    1649.3
10640     Offenbach am Main      DE     HE         98    3503.5
10641  Offenbach Wetterpark      DE     HE        119    7845.6
10637     Frankfurt Airport      DE     HE        111    9441.4
```

The DataFrame has the same columns as the [station list](list.md), plus `distance` (in meters). You can pass it to [`ms.hourly`](../api/meteostat.hourly.md) and the other time series functions directly.

## 🔍 API {#api}

[`meteostat.nearby`](../api/meteostat.nearby.md)
