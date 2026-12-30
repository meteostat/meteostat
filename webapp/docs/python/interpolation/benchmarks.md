---
title: Benchmarks | Interpolation | Python Library
sidebar_label: Benchmarks
sidebar_position: 5
---

# Benchmarks

[`ms.interpolate`](../api/meteostat.interpolate.md) uses angular distance weighting with an elevation-dependent distance, a constant lapse rate for temperatures, conditional interpolation of precipitation and wind directions averaged as wind vectors. This page shows why: for each part, we compared the alternatives from the scientific literature on real weather stations.

## 🧪 Methodology {#methodology}

We used leave-one-out cross-validation[^hofstra]: a weather station's observations are hidden, estimated from its neighbors and compared with what it actually measured.

- **Targets:** 199 stations with daily, 164 with hourly and 151 with monthly data, in 12 regions on five continents, covering flat, coastal, mixed, mountainous and tropical terrain.
- **Neighbors:** up to ten of the nearest stations within 100 km, unless stated otherwise. The median target's nearest neighbor is 24–26 km away.
- **Data:** observations of 2023 (daily), two weeks each in January and July 2023 (hourly) and 2001–2023 (monthly).
- **Model data:** the same periods as the API serves them (see [model data](#model-data)), and 60 additional targets in Germany.
- **Snow depth:** daily data of 80 targets in the Alps, the North German Plain and the Canadian Prairies, November to April of the winters 2018/19 to 2023/24 (see [snow depth](#snow-depth)).
- **Reanalyses:** hourly ERA5 and ERA5-Land data of the same periods, for the daily and hourly targets.
- **Metric:** the mean absolute error (MAE)[^willmott] per target, compared in pairs on the same targets and time steps.

## 🔬 Method {#method}

```chart
{
  "type": "heatmap",
  "title": "Interpolation methods",
  "caption": "Change of the MAE compared with angular distance weighting (ADW). Blue: smaller errors, red: larger errors.",
  "unit": "%",
  "signed": true,
  "decimals": 1,
  "max": 15,
  "categories": ["Daily `temp`", "Daily `tmin`", "Daily `tmax`", "Daily `prcp`", "Daily `rhum`", "Daily `wspd`", "Daily `pres`", "Hourly `temp`", "Hourly `prcp`", "Hourly `rhum`", "Hourly `wspd`", "Hourly `pres`", "Monthly `temp`", "Monthly `prcp`"],
  "columns": ["ADW", "IDW", "Kriging", "Gaussian filter", "Thin plate spline", "Nearest station"],
  "values": [
    [0.0, 1.3, 1.1, 2.9, 22.7, 31.1],
    [0.0, 0.8, 0.4, 3.1, 23.3, 27.1],
    [0.0, 1.7, 2.4, 5.5, 24.5, 29.0],
    [0.0, 0.6, 2.1, 1.3, 2.7, 11.9],
    [0.0, 0.7, 1.2, 1.4, 15.4, 23.9],
    [0.0, 0.4, 0.1, 0.5, 17.0, 20.4],
    [0.0, 1.5, 1.4, 0.2, 16.7, 31.0],
    [0.0, 0.7, 1.9, 3.2, 13.8, 20.7],
    [0.0, 0.3, 2.5, 1.9, 0.0, 10.0],
    [0.0, 0.5, 0.8, 1.7, 14.9, 22.4],
    [0.0, 0.2, 0.2, 0.8, 16.2, 19.1],
    [0.0, 1.7, 3.6, 4.9, 19.0, 20.8],
    [0.0, 0.7, -0.3, 1.2, 26.7, 27.7],
    [0.0, 0.7, 1.7, 3.2, 6.5, 19.5]
  ]
}
```

- **Angular distance weighting (ADW)**, as introduced by Shepard[^shepard] and used for the CRU climate grids[^new], is the most accurate method for almost every parameter. It is inverse distance weighting with a second factor: stations in the same direction as other stations, seen from the point, share their weight.
- **Inverse distance weighting (IDW)** without this factor is 0.2–1.7% less accurate, for every parameter: clusters of stations on one side of the point get too much weight.
- **Ordinary kriging**[^hofstra] is up to 3.6% less accurate: with ten stations, its variogram can't be estimated reliably.
- **The Gaussian filter** of Daymet[^thornton] is slightly less accurate, and **thin plate splines**[^hofstra] extrapolate poorly with few, irregularly spaced stations.
- **The nearest station** alone is 10–31% less accurate, even though nearby stations dominate the weights. Averaging several stations cancels out much of each station's local effects and measurement errors.

## 📡 Number of Stations {#number-of-stations}

```chart
{
  "type": "line",
  "title": "Number of stations",
  "caption": "Change of the MAE compared with up to ten stations within 100 km",
  "unit": "%",
  "signed": true,
  "axis": "Change of the MAE",
  "categories": ["3 within 50 km", "5 within 50 km", "10 within 50 km", "5 within 100 km", "10 within 100 km"],
  "series": [
    {"name": "Daily temp", "values": [15.2, 11.3, 9.8, 3.2, 0.0]},
    {"name": "Daily prcp", "values": [6.1, 4.0, 0.9, 2.9, 0.0]},
    {"name": "Hourly temp", "values": [8.6, 6.6, 4.7, 2.6, 0.0]},
    {"name": "Monthly temp", "values": [22.4, 17.3, 14.8, 8.1, 0.0]}
  ]
}
```

More stations are better, even if they are further away. The density of the station network matters more than the method[^hofstra]. Pass up to ten stations within 100 km, like the [example](./overview.md#example) does.

## ⚖️ Weighting {#weighting}

```chart
{
  "type": "heatmap",
  "title": "Power and elevation weight",
  "caption": "Change of the MAE compared with `power=1.5` and `elevation_weight=300`",
  "unit": "%",
  "signed": true,
  "decimals": 1,
  "max": 6,
  "categories": ["Daily `temp`", "Daily `tmin`", "Daily `tmax`", "Daily `prcp`", "Daily `rhum`", "Daily `wspd`", "Daily `pres`", "Hourly `temp`", "Hourly `prcp`", "Hourly `rhum`", "Hourly `wspd`", "Hourly `pres`", "Monthly `temp`", "Monthly `prcp`"],
  "columns": ["1", "2", "3", "0", "10", "100", "1000"],
  "columnGroups": [{"name": "`power`", "span": 3}, {"name": "`elevation_weight`", "span": 4}],
  "values": [
    [0.0, 0.7, 2.8, 4.2, 4.1, 1.6, 0.5],
    [0.6, 0.2, 1.9, 2.6, 2.5, 1.0, 1.8],
    [1.5, -0.4, 0.6, 4.4, 4.2, 1.2, 1.9],
    [0.1, 0.4, 1.9, 0.7, 0.6, -0.6, 3.0],
    [0.4, 0.2, 1.3, 2.7, 2.5, 1.1, 1.0],
    [-1.2, 1.4, 4.1, 3.7, 3.5, 2.0, -0.8],
    [0.1, 0.3, 1.7, 3.6, 3.4, 0.9, 1.2],
    [1.4, -0.5, -0.1, 3.5, 3.4, 1.4, 1.1],
    [-0.4, 0.2, 2.1, -1.0, -1.0, -0.9, 2.9],
    [0.8, -0.1, 0.8, 2.2, 2.1, 0.8, 0.8],
    [-0.5, 0.9, 3.0, 1.9, 1.9, 1.0, 0.2],
    [1.9, -1.0, -0.9, 3.7, 3.5, 1.0, 1.6],
    [-1.3, 1.7, 5.0, 1.7, 1.5, 0.6, 0.9],
    [1.7, -1.2, -2.0, 4.0, 3.8, 2.0, -0.5]
  ]
}
```

- **`power=1.5`:** 1, 1.5 and 2 are within ±2% of each other; 1.5 is the best compromise across parameters. Higher powers rely too much on the nearest station.
- **`elevation_weight=300`:** 100 m of elevation difference count like 30 km of distance. Weaker elevation weights are 2–4% less accurate for most parameters, a much stronger one is less accurate for daily and hourly precipitation.

```chart
{
  "type": "heatmap",
  "title": "Elevation weight by terrain",
  "caption": "Change of the MAE with `elevation_weight=10` compared with `elevation_weight=300`",
  "unit": "%",
  "signed": true,
  "decimals": 1,
  "max": 15,
  "categories": ["Daily `temp`", "Daily `tmin`", "Daily `tmax`", "Daily `prcp`", "Daily `rhum`", "Daily `wspd`", "Hourly `temp`"],
  "columns": ["Flat", "Coastal", "Mixed", "Mountains"],
  "values": [
    [1.8, 4.3, 1.9, 8.7],
    [2.2, -0.6, 4.5, 3.4],
    [1.1, 2.2, 4.7, 8.4],
    [-0.1, 0.8, 0.7, 1.2],
    [1.8, 4.6, 1.0, 2.7],
    [0.4, 1.1, 1.7, 9.4],
    [2.9, 3.4, 0.9, 5.3]
  ]
}
```

The elevation weight matters most in the mountains, where it lowers the errors of daily mean and maximum temperatures and of wind speeds by about 9%.

## 🏔️ Lapse Rate {#lapse-rates}

```chart
{
  "type": "heatmap",
  "title": "Lapse rates",
  "caption": "Change of the MAE compared with a constant lapse rate of 6.5 °C per 1000 meters",
  "unit": "%",
  "signed": true,
  "decimals": 1,
  "max": 15,
  "categories": ["No adjustment", "Constant: 5 °C/km", "Constant: 6 °C/km", "Constant: 7 °C/km", "Constant: 8 °C/km", "Pairwise gradients", "Pairwise gradients, robust", "Regression of the period", "Regression of the period, robust", "Regression per calendar month, robust", "Regression per time step", "Regression per time step, robust", "Regression per time step, shrunk", "GIDS", "GIDS, robust"],
  "columns": ["`temp`", "`tmin`", "`tmax`", "`temp`", "`temp`"],
  "columnGroups": [{"name": "Daily", "span": 3}, {"name": "Hourly", "span": 1}, {"name": "Monthly", "span": 1}],
  "values": [
    [12.4, 5.0, 12.6, 10.7, 1.5],
    [-0.5, -1.0, 1.0, 0.4, -4.2],
    [-0.5, -0.6, 0.1, -0.1, -1.9],
    [0.9, 0.7, 0.1, 0.4, 2.6],
    [3.8, 2.6, 1.2, 1.8, 8.6],
    [277.8, 144.5, 220.4, 66.4, 47.6],
    [8.9, 3.9, 8.8, 1.1, 6.0],
    [16.5, 4.4, 17.7, 11.7, -0.0],
    [7.5, 2.5, 6.4, 1.5, 3.2],
    [5.4, 1.2, 4.1, 0.0, 3.1],
    [41.1, 32.7, 43.1, 200.5, 22.0],
    [6.8, 3.2, 5.8, 1.7, 5.6],
    [-0.3, -0.5, 0.4, 0.1, -1.0],
    [10.4, 7.8, 9.2, 15.4, 7.5],
    [4.8, 3.0, 4.8, 1.5, 3.6]
  ]
}
```

- **Constant 6.5 °C per 1000 meters**, the lapse rate of the standard atmosphere[^icao]: without an adjustment, temperatures are up to 13% less accurate. Lapse rates of 5–7 °C per 1000 meters differ by only a few percent and in both directions.
- **Lapse rates estimated from the stations** need a large elevation range, which ten stations rarely have. Pairwise gradients and plain regressions produce extreme values. Robust variants avoid them, but stay less accurate. Regressions shrunk towards 6.5 °C per 1000 meters[^stahl] are as accurate as the constant, at a much higher complexity. A constant lapse rate is a robust choice, as Dodson & Marks[^dodson] found, too.

## 🌧️ Precipitation {#precipitation}

A time step is wet if the stations with precipitation have at least half of the total weight. Its amount is the weighted average of the wet stations[^thornton].

```chart
{
  "type": "bar",
  "title": "How often it rains",
  "caption": "Bias of the share of wet time steps, in percentage points: positive values report precipitation too often",
  "unit": " pp",
  "signed": true,
  "axis": "Bias of the share of wet time steps",
  "categories": ["Daily", "Hourly", "Monthly"],
  "series": [
    {"name": "Conditional", "values": [-1.3, -3.5, 0.5]},
    {"name": "Weighted average", "values": [8.1, 1.3, 1.0]}
  ]
}
```

```chart
{
  "type": "bar",
  "title": "Wet or dry",
  "caption": "Share of time steps classified wrongly as wet or dry",
  "unit": "%",
  "axis": "Time steps classified wrongly",
  "categories": ["Daily", "Hourly", "Monthly"],
  "series": [
    {"name": "Conditional", "values": [12.4, 8.3, 1.7]},
    {"name": "Weighted average", "values": [15.8, 9.1, 1.8]}
  ]
}
```

```chart
{
  "type": "bar",
  "title": "Amounts",
  "caption": "Change of the errors of the amounts with conditional interpolation, compared with the weighted average",
  "unit": "%",
  "signed": true,
  "axis": "Change of the error",
  "categories": ["Daily", "Hourly", "Monthly"],
  "series": [
    {"name": "MAE", "values": [-0.1, 2.1, -0.3]},
    {"name": "RMSE", "values": [1.8, 5.9, -0.2]}
  ]
}
```

A plain weighted average reports precipitation whenever any station has some, so it overestimates the number of wet days. Conditional interpolation gets the share of wet days and the classification as wet or dry right more often. The price is slightly larger errors of the amounts, mainly for hourly data: a wet time step that is classified as dry counts fully as an error. For monthly data, almost every month is wet, so both give the same results.

## ❄️ Snow Depth {#snow-depth}

Snow depth is interpolated like precipitation: a day is snow-covered if the stations with snow have at least half of the total weight, and its depth is the weighted average of these stations[^thornton].

```chart
{
  "type": "bar",
  "title": "How often there's snow",
  "caption": "Share of days with snow",
  "unit": "%",
  "axis": "Share of days with snow",
  "categories": ["Observed", "Conditional", "Weighted average"],
  "series": [
    {"name": "Days with snow", "values": [35.4, 33.6, 56.4]}
  ]
}
```

```chart
{
  "type": "bar",
  "title": "Snow depth",
  "caption": "Change of the MAE of snow depths with conditional interpolation, compared with the weighted average",
  "unit": "%",
  "signed": true,
  "axis": "Change of the MAE",
  "categories": ["All targets", "Alps", "North German Plain", "Canadian Prairies"],
  "series": [
    {"name": "Conditional", "values": [-3.9, 0.0, -10.4, 2.7]}
  ]
}
```

- **Snow cover:** a weighted average spreads the snow of any station to the point, so it reports snow on 56% of the days, while there was snow on 35%. Conditional interpolation reports 34%, and classifies days as snow-covered or bare wrongly half as often (11% of the days instead of 25%).
- **Depth:** the MAE is 4% lower, and lower for 69% of the targets, most of all where snow is patchy (North German Plain). The RMSE is 5% higher: a day classified wrongly counts fully as an error.
- **Share:** a share of 0.3 is less accurate. A share of 0.7 has a slightly lower MAE, but reports snow on too few days (29%).

## 🧭 Wind Direction {#wind-direction}

Wind directions are averaged as wind vectors[^mardia], with the wind speed as their length and the same weights as the other parameters.

```chart
{
  "type": "bar",
  "title": "Wind direction",
  "caption": "Mean absolute angular error of hourly wind directions, at wind speeds of at least 5 km/h",
  "unit": "°",
  "axis": "Mean absolute error",
  "categories": ["All hours", "Hours with a calm neighbor"],
  "series": [
    {"name": "Wind vectors", "values": [38.2, 46.3]},
    {"name": "Unit vectors", "values": [40.9, 53.1]},
    {"name": "Nearest station", "values": [45.1, 59.0]}
  ]
}
```

- **Wind vectors:** many stations report calm as 0°, which a plain vector average counts as wind from the north. Weighting directions by wind speed leaves calm out and gives light, shifting winds less weight: the error is 7% lower than with unit vectors, and 13% lower in hours with a calm neighbor. It's lower for 77% of the targets.
- **Nearest station:** its direction is less accurate for 83% of the targets.
- **Arithmetic mean:** wrong around north (350° and 10° average to 180°).

## 🛰️ Model Data {#model-data}

The Meteostat API includes model data by default, e.g. forecasts at precipitation stations without a temperature sensor. We repeated the benchmark with the neighbors' data as the API serves it, including model data, and the targets' observations as the truth. Besides the benchmark's targets, we added 60 random targets across Germany, where about half of the neighbors' values are model data. The charts show temperatures, humidity, wind speed and pressure in 2023.

```chart
{
  "type": "bar",
  "title": "Weight of model data",
  "caption": "Change of the MAE compared with model data counting like observations (model_weight=1)",
  "unit": "%",
  "signed": true,
  "axis": "Change of the MAE",
  "categories": ["Germany, daily", "Germany, hourly", "All regions, daily", "All regions, hourly"],
  "series": [
    {"name": "model_weight=0.5 (default)", "values": [-6.2, -5.8, -0.8, -1.0]},
    {"name": "model_weight=0.3", "values": [-9.2, -8.7, -0.5, -1.1]},
    {"name": "model_weight=0.1", "values": [-10.0, -10.6, 1.5, -0.1]}
  ]
}
```

```chart
{
  "type": "bar",
  "title": "Weight of model data by region",
  "caption": "Change of the MAE with model_weight=0.5 compared with model_weight=1",
  "unit": "%",
  "signed": true,
  "axis": "Change of the MAE",
  "categories": ["North German Plain & Benelux", "Alps", "US Rocky Mountains", "Eastern Brazil", "Canadian Prairies", "Southeast Australia", "Iberia", "British Isles", "US West Coast", "US Midwest & Plains", "Japan", "Norway (south)"],
  "series": [
    {"name": "Daily", "values": [-8.3, -2.5, -2.1, -1.9, -1.3, -1.6, -1.4, -1.1, -0.3, 0.4, 4.9, 6.8]},
    {"name": "Hourly", "values": [-5.5, -2.9, -1.1, -2.4, -2.5, 0.0, -0.8, -1.8, -0.7, 0.3, 1.1, 2.9]}
  ]
}
```

- **Half the weight:** more accurate in Germany, on average, and in 9 of 12 regions for daily data. Model data near the point still counts where observations are far away.
- **Lower weights:** even more accurate in Germany, but up to 28% less accurate in Norway and Japan, where model data is often more accurate than distant observations.
- **Dropping model data** wherever there are observations is similar to `model_weight=0.1`: up to 57% less accurate in Norway.

## 🌍 Reanalyses {#reanalyses}

Reanalyses such as ERA5[^era5] and ERA5-Land[^era5land] provide gridded weather data for any location. We compared them with the interpolation on the same targets and time steps, using the Open-Meteo API[^openmeteo] at each target's coordinates and elevation.

```chart
{
  "type": "bar",
  "title": "Reanalyses",
  "caption": "Change of the MAE of the reanalyses compared with the interpolation, on the same time steps: positive values are less accurate than the interpolation",
  "unit": "%",
  "signed": true,
  "axis": "Change of the MAE",
  "categories": ["Daily `temp`", "Daily `tmin`", "Daily `tmax`", "Daily `prcp`", "Daily `rhum`", "Daily `wspd`", "Daily `pres`", "Hourly `temp`", "Hourly `prcp`", "Hourly `rhum`", "Hourly `wspd`", "Hourly `wdir`", "Hourly `pres`"],
  "series": [
    {"name": "ERA5", "values": [26.8, 38.9, 33.1, 37.2, 28.0, 3.7, 49.9, 17.4, 18.8, 16.4, 0.3, -12.6, 18.3]},
    {"name": "ERA5-Land", "values": [48.5, 56.6, 64.8, null, 51.6, null, null, 37.2, null, 34.0, null, null, null]}
  ]
}
```

- **Temperature, humidity, pressure and precipitation:** the interpolation is clearly more accurate: 16–50% for ERA5 and 34–65% for ERA5-Land. Reanalysis grid cells are 9–31 km wide, so they smooth out local conditions that nearby stations still capture.
- **Wind:** ERA5 is about as accurate for wind speed and 13% more accurate for wind direction. Wind depends strongly on each station's exposure, so neighboring stations likely tell less about it.
- **Tropics:** in the tropical regions, ERA5 is more accurate for daily mean temperatures.

ERA5 assimilates observations, possibly the target's own, so the comparison favors the reanalyses. Daily values are UTC days, aggregated from hourly reanalysis data. ERA5-Land provides no precipitation or wind data via Open-Meteo, and monthly data isn't compared.

[^shepard]: Shepard, D. (1968). A two-dimensional interpolation function for irregularly-spaced data. _Proceedings of the 1968 23rd ACM National Conference_, 517–524. [doi:10.1145/800186.810616](https://doi.org/10.1145/800186.810616)

[^hofstra]: Hofstra, N., Haylock, M., New, M., Jones, P., & Frei, C. (2008). Comparison of six methods for the interpolation of daily, European climate data. _Journal of Geophysical Research: Atmospheres_, 113, D21110. [doi:10.1029/2008JD010100](https://doi.org/10.1029/2008JD010100)

[^willmott]: Willmott, C. J., & Matsuura, K. (2005). Advantages of the mean absolute error (MAE) over the root mean square error (RMSE) in assessing average model performance. _Climate Research_, 30(1), 79–82. [doi:10.3354/cr030079](https://doi.org/10.3354/cr030079)

[^icao]: International Civil Aviation Organization (1993). _Manual of the ICAO Standard Atmosphere_ (Doc 7488/3, 3rd ed.). Montreal: ICAO.

[^thornton]: Thornton, P. E., Running, S. W., & White, M. A. (1997). Generating surfaces of daily meteorological variables over large regions of complex terrain. _Journal of Hydrology_, 190(3–4), 214–251. [doi:10.1016/S0022-1694(96)03128-9](<https://doi.org/10.1016/S0022-1694(96)03128-9>)

[^mardia]: Mardia, K. V., & Jupp, P. E. (2000). _Directional Statistics_. Chichester: Wiley. [doi:10.1002/9780470316979](https://doi.org/10.1002/9780470316979)

[^new]: New, M., Hulme, M., & Jones, P. (2000). Representing twentieth-century space–time climate variability. Part II: Development of 1901–96 monthly grids of terrestrial surface climate. _Journal of Climate_, 13(13), 2217–2238. [doi:10.1175/1520-0442(2000)013<2217:RTCSTC>2.0.CO;2](<https://doi.org/10.1175/1520-0442(2000)013%3C2217:RTCSTC%3E2.0.CO;2>)

[^stahl]: Stahl, K., Moore, R. D., Floyer, J. A., Asplin, M. G., & McKendry, I. G. (2006). Comparison of approaches for spatial interpolation of daily air temperature in a large region with complex topography and highly variable station density. _Agricultural and Forest Meteorology_, 139(3–4), 224–236. [doi:10.1016/j.agrformet.2006.07.004](https://doi.org/10.1016/j.agrformet.2006.07.004)

[^dodson]: Dodson, R., & Marks, D. (1997). Daily air temperature interpolated at high spatial resolution over a large mountainous region. _Climate Research_, 8(1), 1–20. [doi:10.3354/cr008001](https://doi.org/10.3354/cr008001)

[^era5]: Hersbach, H., Bell, B., Berrisford, P., et al. (2020). The ERA5 global reanalysis. _Quarterly Journal of the Royal Meteorological Society_, 146(730), 1999–2049. [doi:10.1002/qj.3803](https://doi.org/10.1002/qj.3803). Contains modified Copernicus Climate Change Service information (2023).

[^era5land]: Muñoz-Sabater, J., Dutra, E., Agustí-Panareda, A., et al. (2021). ERA5-Land: a state-of-the-art global reanalysis dataset for land applications. _Earth System Science Data_, 13, 4349–4383. [doi:10.5194/essd-13-4349-2021](https://doi.org/10.5194/essd-13-4349-2021)

[^openmeteo]: Zippenfenig, P. (2023). _Open-Meteo.com Weather API_. Zenodo. [doi:10.5281/zenodo.7970649](https://doi.org/10.5281/zenodo.7970649). Data licensed under CC BY 4.0.
