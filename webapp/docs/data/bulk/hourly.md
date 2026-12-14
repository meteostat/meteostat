---
title: Hourly Bulk Data | Datasets
sidebar_label: Hourly Data
sidebar_position: 1
---

# Hourly Data

This endpoint provides **one Parquet file per year**. The provided data is aggregated from historical databases, METAR reports and SYNOP data.

## Endpoints

Annual data dumps, including model data as a substitute for missing observations, are available here:

```
https://data.meteostat.net/hourly/{year}.parquet
```

Please replace `{year}` with the desired year number.

## Structure

Parquet files use a columnar storage format. The columns correspond to the parameter codes described [here](/parameters?g=hourly&d=1).

Each file contains **one row group per day**, with rows sorted by station, then time. This lets Parquet readers fetch a single day across all weather stations without downloading the whole file. To access the data of individual weather stations, use the [time series](/data/timeseries) files instead.

More information on the data formats and weather condition codes is available [here](/formats).

:::tip[Geographical Coordinates]
The Parquet files only contain the station ID, but not the geographical coordinates. To retrieve the coordinates, please download the [weather stations](/data/weather-stations#parquet) Parquet file and join it based on the station ID.
:::

### Data Sources

Each data column has a corresponding source column with the `_source` suffix.
