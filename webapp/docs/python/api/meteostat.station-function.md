---
title: meteostat.station | API Reference | Python Library
sidebar_label: ms.station
sidebar_position: 12
---

# meteostat.station

Get the metadata of a weather station.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/station.py)

The metadata is read from the Meteostat [weather stations](/data/weather-stations) Parquet file, which is cached
locally (see [`stations_parquet_ttl`](./meteostat.config.md#properties)).

## Parameters

| Parameter    | Description                                 | Data Type | Default Value |
| ------------ | ------------------------------------------- | --------- | ------------- |
| `station_id` | The Meteostat ID of the weather station     | `str`     | Required      |

## Returns

[`Station`](./meteostat.Station.md) or `None`

`None` if there is no weather station with this ID.

## Example

```python
import meteostat as ms

# highlight-next-line
station = ms.station('72503')  # LaGuardia Airport

print(station)
```
