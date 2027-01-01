---
title: Parameters | Interpolation | Python Library
sidebar_label: Parameters
sidebar_position: 4
---

# Parameters

Most parameters are a weighted average of the stations' values. Some need special handling.

## 🌧️ Precipitation {#precipitation}

Precipitation is interpolated conditionally, as in Daymet[^thornton] and in the comparison of Hofstra et al.[^hofstra]. First, the interpolation decides whether there was any precipitation: if the stations with precipitation have at least half of the total weight, it's a wet time step, otherwise a dry one (no precipitation). The amount of a wet time step is the weighted average of the stations with precipitation only.

A plain weighted average would spread small amounts from any station to the point, so it would report precipitation on too many days. With conditional interpolation, the share of wet time steps is much closer to the actual one, while the errors of the amounts stay about the same (see [benchmarks](./benchmarks.md#precipitation)).

## ❄️ Snow Depth {#snow-depth}

Snow depth is interpolated conditionally, like precipitation: if the stations with snow have at least half of the total weight, the point is snow-covered, and its snow depth is the weighted average of the stations with snow only. Otherwise, there's no snow (0 cm).

A plain weighted average would spread a thin layer of snow from any snow-covered station to the point, so it would report snow on far too many days. The values aren't adjusted for elevation: stations at a different elevation only count less (see [station weighting](./weighting.md)). See [benchmarks](./benchmarks.md#snow-depth).

## 🧭 Wind Direction {#wind-direction}

Wind directions are averaged as wind vectors (the resultant wind[^mardia]): each station's wind is a vector in its direction with the wind speed as its length, and the direction of the weighted sum of these vectors is the interpolated direction. The average of 350° and 10° is 0°, not 180° as a plain average of the numbers would be. Calm, which many stations report as 0°, doesn't pull the direction to north, and light, shifting winds count less than strong ones (see [benchmarks](./benchmarks.md#wind-direction)). A direction without a wind speed is left out. If there's no wind at any station, or the winds cancel each other out completely, there's no direction (`NaN`).

## 💧 Dew Point {#dew-point}

Dew points (`dwpt`) are calculated from the interpolated temperature and relative humidity if the time series has both. Temperatures and dew points often come from different stations, so their separate averages can contradict each other. Without the temperature or humidity, the stations' dew points are averaged, adjusted to the elevation of the point like temperatures. If a station at the exact location of the point has a dew point, it's used directly.

## ☁️ Categorical Parameters {#categorical-parameters}

Cloud cover (`cldc`) and weather condition codes (`coco`) can't be averaged. The interpolation uses the value of the nearest station with data.

[^thornton]: Thornton, P. E., Running, S. W., & White, M. A. (1997). Generating surfaces of daily meteorological variables over large regions of complex terrain. _Journal of Hydrology_, 190(3–4), 214–251. [doi:10.1016/S0022-1694(96)03128-9](<https://doi.org/10.1016/S0022-1694(96)03128-9>)

[^hofstra]: Hofstra, N., Haylock, M., New, M., Jones, P., & Frei, C. (2008). Comparison of six methods for the interpolation of daily, European climate data. _Journal of Geophysical Research: Atmospheres_, 113, D21110. [doi:10.1029/2008JD010100](https://doi.org/10.1029/2008JD010100)

[^mardia]: Mardia, K. V., & Jupp, P. E. (2000). _Directional Statistics_. Chichester: Wiley. [doi:10.1002/9780470316979](https://doi.org/10.1002/9780470316979)

## 🔍 API {#api}

[`meteostat.interpolate`](../api/meteostat.interpolate.md)
