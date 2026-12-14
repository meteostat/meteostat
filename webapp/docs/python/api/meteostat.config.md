---
title: meteostat.config | API Reference | Python Library
sidebar_label: ms.config
sidebar_position: 24
---

# meteostat.config

Configure the behavior of the Meteostat Python library.

- **Type:** _Singleton_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/config.py)

The `meteostat.config` module allows you to customize how the Meteostat library retrieves, caches, and processes weather data. Configuration options can be modified at runtime, changed temporarily with [`override`](./meteostat.config.override.md), and set via environment variables (e.g. `MS_CACHE_DIRECTORY`, see [`get_env_name`](./meteostat.config.get_env_name.md)).

## Properties

For default values, please refer to the [source code](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/config.py#L195).

| Property                         | Description                                                                                                                                                                                                                      | Type                                          |
| -------------------------------- | -------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- | --------------------------------------------- |
| `block_large_requests`           | Whether to block large requests to prevent excessive data usage (default `True`). Requests are considered large based on the number of weather stations and period of time requested.                                            | `bool`                                        |
| `include_model_data`             | Whether to include model data, i.e. data of forecast or (re)analysis grade such as DWD MOSMIX or ERA5 (default `True`). This is the default of the `model` argument of [`ms.hourly`](./meteostat.hourly.md) and the other time series functions. | `bool`                                        |
| `cache_enable`                   | Enable or disable caching of data. If `True`, caching is enabled (default).                                                                                                                                                      | `bool`                                        |
| `cache_directory`                | Directory path for cached data.                                                                                                                                                                                                  | `str`                                         |
| `cache_ttl`                      | Maximum time-to-live for cached data (seconds). Most cached data defines its own, usually shorter TTL; `cache_ttl` caps it. Also the default age for [`ms.purge`](./meteostat.purge.md).                                        | `int`                                         |
| `cache_autoclean`                | Automatically clean up expired cache files upon interaction with the cache (default `True`).                                                                                                                                     | `bool`                                        |
| `network_proxies`                | Dictionary of proxy servers for requests. Please refer to the [Requests documentation](https://requests.readthedocs.io/en/latest/user/advanced/#proxies) for more information.                                                   | `Dict[str, str]` or `None`                    |
| `network_timeout`                | Timeout for HTTP requests (seconds).                                                                                                                                                                                             | `int`                                         |
| `network_max_retries`            | Number of retries for HTTP requests which fail with a server error (5xx) or a connection error.                                                                                                                                  | `int`                                         |
| `user_agent`                     | User-Agent for all HTTP requests. If `None`, `meteostat/<version>` is used. Also satisfies the MET Norway and Aviation Weather Center providers, which require a unique User-Agent.                                               | `str` or `None`                               |
| `stations_parquet_endpoint`      | URL of the [weather stations](/data/weather-stations) Parquet file, used by [`ms.station`](./meteostat.station-function.md), [`ms.stations`](./meteostat.stations.md) and [`ms.nearby`](./meteostat.nearby.md).               | `str`                                         |
| `stations_parquet_ttl`           | Time-to-live for the cached weather stations file (seconds).                                                                                                                                                                     | `int`                                         |
| `inventory_parquet_endpoint`     | URL of the inventory Parquet file, used by [`ms.inventory`](./meteostat.inventory-function.md).                                                                                                                                 | `str`                                         |
| `inventory_parquet_ttl`          | Time-to-live for the cached inventory file (seconds).                                                                                                                                                                            | `int`                                         |
| `observations_endpoint`          | URL of the real-time observations Parquet file (`Provider.OBSERVATIONS`).                                                                                                                                                        | `str`                                         |
| `observations_ttl`               | Time-to-live for the cached real-time observations file (seconds). The file is regenerated every few minutes.                                                                                                                   | `int`                                         |
| `lapse_rate_parameters`          | Parameters for lapse rate adjustment. These parameters are adjusted based on altitude differences to improve temperature estimates during interpolation.                                                                          | [`List[Parameter]`](./meteostat.Parameter.md) |
| `hourly_endpoint`                | Endpoint URL for [hourly data](../../data/timeseries/hourly.md).                                                                                                                                                                 | `str`                                         |
| `daily_endpoint`                 | Endpoint URL for [daily data](../../data/timeseries/daily.md).                                                                                                                                                                   | `str`                                         |
| `monthly_endpoint`               | Endpoint URL for [monthly data](../../data/timeseries/monthly.md).                                                                                                                                                               | `str`                                         |
| `dwd_ftp_host`                   | FTP host for DWD data downloads.                                                                                                                                                                                                 | `str`                                         |
| `dwd_hourly_modes`               | DWD hourly data modes (recent/historical) to consider when retrieving data. If `None`, applicable modes are used automatically.                                                                                                  | `List[str]` or `None`                         |
| `dwd_daily_modes`                | DWD daily data modes (recent/historical) to consider when retrieving data. If `None`, applicable modes are used automatically.                                                                                                   | `List[str]` or `None`                         |
| `dwd_climat_modes`               | DWD CLIMAT data modes (recent/historical) to consider when retrieving data. If `None`, applicable modes are used automatically.                                                                                                  | `List[str]` or `None`                         |
| `dwd_mosmix_staleness_threshold` | Maximum age of the latest DWD MOSMIX forecast (seconds) before it is considered stale.                                                                                                                                           | `int`                                         |
| `aviationweather_endpoint`       | NOAA Aviation Weather Center API endpoint.                                                                                                                                                                                       | `str`                                         |
| `aviationweather_user_agent`     | User agent for the Aviation Weather Center API. Takes precedence over `user_agent`.                                                                                                                                              | `str` or `None`                               |
| `metno_forecast_endpoint`        | Met.no forecast API endpoint.                                                                                                                                                                                                    | `str`                                         |
| `metno_user_agent`               | User agent for Met.no APIs. Takes precedence over `user_agent`. Please refer to the [Met.no API documentation](https://api.met.no/doc/TermsOfService) for more information.                                                     | `str` or `None`                               |
| `gsa_api_base_url`               | Base URL for the GeoSphere Austria API.                                                                                                                                                                                          | `str`                                         |
| `era5_endpoint`                  | Endpoint of the ERA5 data store.                                                                                                                                                                                                 | `str`                                         |
| `copernicus_cds_api_key`         | API key for the Copernicus Climate Data Store, required by the ERA5 provider.                                                                                                                                                   | `str` or `None`                               |

## Methods

- [`override`](./meteostat.config.override.md) - Change settings temporarily, inside a `with` block
- [`load_env`](./meteostat.config.load_env.md) - Parse environment variables and update the configuration
- [`get_env_name`](./meteostat.config.get_env_name.md) - Get the full environment variable name for a configuration option

## Examples

```python
import meteostat as ms

# Set the cache directory
ms.config.cache_directory = '/path/to/cache'

# Identify your application in all HTTP requests
ms.config.user_agent = 'my-app/1.0 (contact@example.com)'
```
