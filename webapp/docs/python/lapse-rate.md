---
title: Lapse Rate | Python Library
sidebar_label: Lapse Rate
sidebar_position: 8
---

# Lapse Rate

:::danger[Deprecated]
`ms.lapse_rate()` is deprecated and will be removed in Meteostat 3. Its lapse rates are unreliable for interpolation. [`ms.interpolate`](./api/meteostat.interpolate.md) uses a constant lapse rate of 6.5 °C per 1000 meters by default, which was more accurate in our [benchmarks](./interpolation/benchmarks.md#lapse-rates).
:::

Meteostat provides a function to calculate the lapse rate for temperature parameters based on weather data from multiple stations. The lapse rate is defined as the rate of temperature change with elevation and expressed in °C per 1000 meters. The standard lapse rate in the troposphere is approximately 6.5 °C per 1000 meters, but actual values can vary based on local atmospheric conditions.

:::tip
A negative lapse rate value indicates an increase in temperature with elevation, which can happen in certain weather conditions, such as temperature inversions.
:::

## 🧪 Usage {#usage}

The lapse rate tells you how temperatures change with elevation in an area and period.

:::warning[Interpolation]
In our [interpolation benchmarks](./interpolation/benchmarks.md#lapse-rates), lapse rates calculated with `ms.lapse_rate()` from the nearby stations made interpolated temperatures much less accurate than the default of 6.5 °C per 1000 meters, even with ten stations within 100 km. The function averages the gradients of all pairs of stations, and pairs at similar elevations can produce extreme gradients. Don't pass its result to `ms.interpolate`.
:::

## 🚀 Example {#example}

First, we need to get multiple weather stations in a specific area with some variety in elevation. Here are some stations in the Taunus mountain range area in Germany (`ms.nearby(point, limit=10)`, see below):

```
                           name  elevation  distance
id
D2329  Bad Homburg (Filterwerk)        255    9529.6
10635          Kleiner Feldberg        805   11673.6
D5300          Waldems-Reinborn        380   11758.2
D0837              Camberg, Bad        244   14954.4
D5416               Weilmünster        183   15032.3
EDEV0      Friedberg / Ockstadt        146   16664.6
D5225    Vilbel, Bad-Dortelweil        125   20873.2
D3413        Münzenberg-Gambach        155   22291.0
D1424        Frankfurt  Westend        124   24303.5
D5541        Wiesbaden-Auringen        263   24316.3
```

As you can see, we have stations with different elevations ranging from 124 m to 805 m.

Now, we can fetch hourly temperature data for these stations and calculate the lapse rate. Here's the full example:

```python
from datetime import datetime
import meteostat as ms

# Set location and time period
point = ms.Point(50.3167, 8.5, 320)  # Neu-Anspach, Germany
start = datetime(2020, 1, 1)
end = datetime(2020, 1, 31)

# Get nearby weather stations
stations = ms.nearby(point, limit=10)

# Get hourly temperature data from these stations
ts = ms.hourly(stations, start, end, parameters=[ms.Parameter.TEMP])

# Calculate lapse rate
lapse_rate = ms.lapse_rate(ts)

print(lapse_rate)
```

This would output something like `8.9618535745605`, indicating a lapse rate of approximately 8.96 °C per 1000 meters (or approximately 0.896 °C per 100 meters) of elevation gain. This value is slightly higher than the standard lapse rate of 6.5 °C per 1000 meters, which can occur due to local atmospheric conditions.

## 🔍 API {#api}

[`meteostat.lapse_rate`](./api/meteostat.lapse_rate.md)
