---
title: Station Weighting | Interpolation | Python Library
sidebar_label: Station Weighting
sidebar_position: 2
---

# Station Weighting

How much each nearby station contributes to an interpolated value.

## ⚖️ Angular Distance Weighting (ADW) {#angular-distance-weighting}

Every value is a weighted average of the values of the nearby stations. The weights follow angular distance weighting, as introduced by Shepard[^shepard] and used for the CRU climate grids[^new]. Each station's weight is the product of two factors:

- **Distance:** `1 / d^p`, where `d` is the station's effective distance to the point and `p` the [`power`](../api/meteostat.interpolate.md#parameters) (default: 1.5). Closer stations get more weight.
- **Direction:** `1 + a`, where `a` is the mean of `1 − cos θ` over the other stations, weighted by their distance weights, and `θ` is the angle between the two stations, seen from the point. A station in the same direction as other stations adds little new information, so its `a` is small (0 if all stations are in the same direction). A station on its own on the other side of the point gets up to three times its distance weight.

For each time step and parameter, only the stations with data are used.

The effective distance combines the horizontal distance and the elevation difference: `sqrt(distance² + (elevation difference × elevation_weight)²)`. With the default [`elevation_weight`](../api/meteostat.interpolate.md#parameters) of 300, an elevation difference of 100 m counts like a distance of 30 km. So stations at a similar elevation as the point get more weight than stations that are closer but much higher or lower. Elevation matters a lot for temperature, humidity and wind, which differ between valleys, slopes and mountain tops.

## 📍 Stations at the Point {#stations-at-the-point}

If a station is at the exact location of the point, its values are used as they are, wherever it has data. The other stations fill its gaps. Nearby stations don't need a special rule: the distance weights give them most of the weight anyway. With the defaults, the distance weight of a station 2 km away at the same elevation is about five times that of nine stations 25 km away together. Its values still blend a little with the others', which makes the result more accurate than the station's own values alone (see [benchmarks](./benchmarks.md#method)).

## 🛰️ Model Data {#model-data}

Some stations have model data (forecasts such as met.no or DWD MOSMIX, or reanalyses such as ERA5) instead of observations for some parameters or time steps. Precipitation stations, for example, often have no temperature sensor, so their temperatures are forecasts. Model data has half the weight of observations: the [`model_weight`](../api/meteostat.interpolate.md#parameters) (default: 0.5) multiplies the weight of every model value. Where stations have both, observations dominate. Where there are only model values, they're used as they are.

Where model data is more accurate than distant observations, it still helps. Where dense observations are available, as in Germany, it lowers the errors of temperatures and humidity by 6–11% compared with counting model data like observations (see [benchmarks](./benchmarks.md#model-data)).

## 📡 Number of Stations {#number-of-stations}

More stations make the interpolation more accurate, as long as they are within a reasonable distance. Up to ten stations within 100 km work well: compared with five stations within 50 km, they lower the errors of daily temperatures by about 10% (see [benchmarks](./benchmarks.md#number-of-stations)). That's also what the [Meteostat API](../../api/point/overview.md) uses.

:::info
By default, the library loads data of at most ten stations per request. Set [`config.block_large_requests`](../api/meteostat.config.md) to `False` for more.
:::

[^shepard]: Shepard, D. (1968). A two-dimensional interpolation function for irregularly-spaced data. _Proceedings of the 1968 23rd ACM National Conference_, 517–524. [doi:10.1145/800186.810616](https://doi.org/10.1145/800186.810616)

[^new]: New, M., Hulme, M., & Jones, P. (2000). Representing twentieth-century space–time climate variability. Part II: Development of 1901–96 monthly grids of terrestrial surface climate. _Journal of Climate_, 13(13), 2217–2238. [doi:10.1175/1520-0442(2000)013<2217:RTCSTC>2.0.CO;2](<https://doi.org/10.1175/1520-0442(2000)013%3C2217:RTCSTC%3E2.0.CO;2>)

## 🔍 API {#api}

[`meteostat.interpolate`](../api/meteostat.interpolate.md)
