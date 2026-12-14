---
title: Real-Time Observations | Datasets
sidebar_label: Real-Time Observations
sidebar_position: 4
---

# Real-Time Observations

This endpoint provides **a single Parquet file** containing the latest real-time observations of all actively reporting weather stations. It's regenerated every few minutes and covers a rolling window of the last few days.

## Endpoints

The real-time observations of all weather stations are available here:

```
https://data.meteostat.net/observations.parquet
```

## Structure

Parquet files use a columnar storage format. The file holds one row per weather station, observation time and source with the following columns:

| Column    | Description                                                                               |
| :-------- | :---------------------------------------------------------------------------------------- |
| `station` | Weather station ID                                                                        |
| `time`    | Observation time (UTC), **not** rounded to the full hour (e.g. `08:50` for METAR reports) |
| `source`  | [Data provider](/providers) of the observation, e.g. `metar` or `dwd_poi`                 |

The remaining columns `temp`, `rhum`, `prcp`, `snwd`, `wdir`, `wspd`, `wpgt`, `pres`, `tsun`, `cldc` and `coco` correspond to the parameter codes described [here](/parameters?g=hourly&d=1). Not every source reports every parameter, so missing values are common. Unlike the bulk data, the file has no `_source` columns.

The file contains a single row group with rows sorted by station, time and source. It's small enough (a few MB) to be downloaded as a whole.

More information on the data formats and weather condition codes is available [here](/formats).

:::warning[Raw Observations]
Unlike the [hourly bulk data](/data/bulk/hourly), observations are neither aggregated nor validated. A weather station may have **multiple rows for the same time** if several sources reported it. The observations are merged into the hourly data by the regular update jobs.
:::

:::tip[Geographical Coordinates]
The Parquet file only contains the station ID, but not the geographical coordinates. To retrieve the coordinates, please download the [weather stations](/data/weather-stations#parquet) Parquet file and join it based on the station ID.
:::
