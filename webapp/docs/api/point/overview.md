---
title: Point Data | JSON API
sidebar_label: Point Data
id: api-point-overview
slug: /api/point
sidebar_position: 1
---

# Point Data

While weather stations provide data that was measured at a specific location, point data is available for any geographic location. This interface reduces complexity for API users as it does not require knowledge about the available weather stations. Instead, data can be retrieved directly.

## Remarks

Point data **only returns data if there is at least one nearby weather station** that reported observations in the desired period. The model's quality is varying based on the number and proximity of nearby weather stations.

## Data Model

Point data provides more complete time series, as observations of multiple stations are joined together. The data output is being interpolated based on the geographical distance between the different weather stations and the reference point of the query. Additionally, Meteostat adjusts measurements based on environmental circumstances and differences in altitude.

Meteostat interpolates the data of up to ten of the nearest weather stations within 100 km, using angular distance weighting with an elevation-dependent distance and a lapse rate adjustment for temperatures. Precipitation is interpolated conditionally (wet or dry first, then the amount), and wind directions are averaged as vectors. See [Interpolation](../../python/interpolation/overview.md) for the methods and [Interpolation Benchmarks](../../python/interpolation/benchmarks.md) for their accuracy.

Meteostat projects the existing observations which are provided by weather stations around the world to the location specified in the request. For more precise model output, please provide the elevation of your location using the `alt` parameter.

## 👀 Learn More {#learn-more}

::doc-cards
