---
title: meteostat.stations | API Reference | Python Library
sidebar_label: ms.stations
sidebar_position: 13
---

# meteostat.stations

Get the list of all weather stations.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/stations.py)

The list is read from the Meteostat [weather stations](/data/weather-stations) Parquet file, which is cached locally
(see [`stations_parquet_ttl`](./meteostat.config.md#properties)). Filter it with pandas to find the stations you need.

## Parameters

This function does not accept any parameters.

## Returns

[`DataFrame`](https://pandas.pydata.org/docs/reference/api/pandas.DataFrame.html)

All weather stations, indexed by Meteostat ID (`id`). Each station's names and identifiers are spread over one column
per language or identifier type. A missing name or identifier is a missing value.

| Column                 | Description                                                    |
| ---------------------- | -------------------------------------------------------------- |
| `name`                 | The (usually English) name of the station                      |
| `names_<language>`     | The name in another language, e.g. `names_de`                  |
| `country`              | ISO 3166-1 alpha-2 country code                                |
| `region`               | ISO 3166-2 state or region code                                |
| `latitude`             | The latitude in degrees                                        |
| `longitude`            | The longitude in degrees                                       |
| `elevation`            | The elevation in meters                                        |
| `timezone`             | The IANA time zone name                                        |
| `identifiers_<type>`   | An identifier of the station, e.g. `identifiers_wmo` or `identifiers_icao` |

The DataFrame can be passed to [`ms.hourly`](./meteostat.hourly.md) and the other time series functions directly.

## Example

```python
import meteostat as ms

# highlight-next-line
stations = ms.stations()

# All stations in Germany with a WMO ID
stations = stations[(stations['country'] == 'DE') & stations['identifiers_wmo'].notna()]

print(stations[['name', 'identifiers_wmo']])
```
