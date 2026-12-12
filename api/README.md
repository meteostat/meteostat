# Meteostat API

RESTful JSON API for accessing historical weather data and meta information.

> **Status:** Concept, with a skeleton app (`create_app()`, `GET /health`). Requires [Meteostat Python](../python) 2.3 or later.

## Conventions

### Base URL and versioning

All endpoints are served without a version prefix, e.g. `https://api.meteostat.net/stations`. The legacy API (v1) is served under `/v1/...` by `api-internal` (see [Internal Use](#internal-use)). Therefore:

- No top-level resource may be named `v1`.
- Changes to the endpoints below must be backward-compatible.

### Resources

- **Weather stations** are stored resources with an ID, so the ID is part of the path: `/stations/{id}/...`.
- **Points** are computed from coordinates, so the coordinates are query parameters: `/point/...?lat=…&lon=…`.
- Each **granularity** (`hourly`, `daily`, `monthly`, `normals`) has its own endpoint, because each has its own parameters, limits and response schema.

### Response format

Successful responses are JSON objects with two keys:

```json
{
  "meta": {},
  "data": []
}
```

- Unknown resources (e.g. an unknown station) return `404`.
- A valid request without data in the requested range returns `200` with `data: []`.
- For `/latest`, "no recent data" returns `200` with `data: null`.

Time series endpoints also return CSV when requested with `Accept: text/csv`.

### Meta data

Data endpoints include the following in `meta`:

| Key           | Description                                                                 |
| ------------- | --------------------------------------------------------------------------- |
| `units`       | Unit of each returned parameter, e.g. `{"temp": "°C", "prcp": "mm"}`       |
| `attribution` | Attribution text for all providers that contributed to the response         |
| `licenses`    | Licenses of these providers, e.g. `[{"name": "CC BY 4.0", "url": "…", "commercial": true}]` |
| `stations`    | Point endpoints only: the weather stations used, with their distance        |

### Errors

All errors use [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) (`application/problem+json`):

```json
{
  "type": "about:blank",
  "title": "Bad Request",
  "status": 400,
  "detail": "Invalid parameter 'dwpt'. Allowed values: temp, rhum, prcp, ...",
  "invalid_params": [{ "name": "parameters", "reason": "..." }]
}
```

- Validation errors return `400`.
- `500` responses never contain exception details.

### Dates and times

| Granularity | `start` / `end` format             | Output format                         |
| ----------- | ---------------------------------- | ------------------------------------- |
| hourly      | ISO 8601 date or datetime          | ISO 8601 datetime with offset, e.g. `2024-01-01T13:00:00+01:00` |
| daily       | `YYYY-MM-DD`                       | `YYYY-MM-DD`                          |
| monthly     | `YYYY-MM`                          | `YYYY-MM`                             |
| normals     | `YYYY`                             | Month (`1`–`12`)                      |

- `end` is inclusive.
- For hourly data, `start` and `end` are read in the requested `timezone` (default `UTC`), and output is converted to it.
- `start` and `end` are required for hourly and daily data.
- The maximum date range is configurable (see [Configuration](#configuration)).

### Common parameters for data endpoints

| Parameter    | Description                                                                                               |
| ------------ | --------------------------------------------------------------------------------------------------------- |
| `parameters` | Comma-separated list of meteorological parameters, e.g. `temp,prcp`. Allowed values and default: the granularity's default parameters (see `GET /parameters`). `time` is always included. |
| `units`      | Unit system: `metric` (default), `si` or `imperial`.                                                      |
| `model`      | Include model data (`true`, default) or not (`false`).                                                    |
| `sources`    | If `true`, each row includes a `sources` object with the provider of each value.                         |

Example row with `sources=true`:

```json
{"time": "2024-01-01T12:00:00+00:00", "temp": 3.1, "prcp": 0.2,
 "sources": {"temp": "metar", "prcp": "dwd_hourly"}}
```

### Caching

Responses include `Cache-Control` headers based on the granularity and on how recent the requested data is. Point coordinates are rounded to 3 decimal places (~110 m) *before* computing, so that near-identical requests share cache entries. `meta` contains the rounded coordinates.

## Endpoints

### Weather Stations

#### List and Search Stations

```
GET /stations
```

| Parameter | Description                                                                 |
| --------- | --------------------------------------------------------------------------- |
| `q`       | Search term, matched against station names in all languages, WMO and ICAO IDs |
| `country` | ISO 3166-1 alpha-2 country code                                             |
| `region`  | ISO 3166-2 region code                                                      |
| `wmo`     | WMO station ID                                                              |
| `icao`    | ICAO airport code                                                           |
| `lat`     | Latitude; requires `lon`                                                    |
| `lon`     | Longitude; requires `lat`                                                   |
| `radius`  | Search radius in meters; requires `lat` and `lon`                           |
| `limit`   | Number of results; default `10`, maximum `100`                              |
| `offset`  | Number of results to skip                                                   |
| `fields`  | Comma-separated list of fields to include                                   |

- Filters can be combined.
- With `lat`/`lon`, results are sorted by distance and include `distance` in meters. Otherwise they are sorted by `id`.
- `meta.total` contains the total number of matches.

Examples:

```
GET /stations?country=DE&q=frankfurt
GET /stations?lat=50.11&lon=8.68&radius=50000&limit=5
GET /stations?wmo=10637
GET /stations?icao=EDDF
```

#### Get Station

```
GET /stations/{id}
```

| Parameter | Description                                                          |
| --------- | -------------------------------------------------------------------- |
| `fields`  | Comma-separated list of fields to include, e.g. `names` for all languages |

`name` is the English name. Names in all languages are only included as `names` when requested through `fields`.

#### Station Inventory

```
GET /stations/{id}/inventory
```

Data availability per provider and parameter. `data` is an array with one object per row of `ms.inventory(station).df`:

```json
{
  "meta": {},
  "data": [
    { "provider": "climat", "parameter": "temp", "start": "1977-07-01", "end": "2026-09-01", "completeness": 100 },
    { "provider": "hourly", "parameter": "temp", "start": "1934-01-01", "end": "2026-12-09", "completeness": 98 }
  ]
}
```

- Includes all providers, both Meteostat's datasets (`hourly`, `daily`, `monthly`) and the individual providers (e.g. `dwd_hourly`, `metar`).
- Rows are sorted by `provider` and `parameter`, like the library's index. `station` is left out, because it's part of the path.
- `start` and `end` are dates (`YYYY-MM-DD`).
- `completeness` is a percentage (`0`–`100`).

#### Latest Observations

```
GET /stations/{id}/latest
```

The newest value of each parameter within a maximum age (configurable, e.g. 3 hours).

- Based on Meteostat's [real-time observations](https://meteostat.net/docs/data/bulk/observations), read through the library's hourly interface:
  ```python
  ms.hourly(station, start, end, parameters=..., providers=[ms.Provider.OBSERVATIONS])
  ```
  The library aggregates the raw reports to hourly records (each report counts towards the next full hour, e.g. 08:50 towards 09:00), merges sources by priority and converts units. The Meteostat API doesn't read the observations file itself.
- For each parameter, the most recent hour with a value is used.
- Parameters without a value within the maximum age are omitted.
- `time` is the newest hour used. With `sources=true`, each value also includes its own time and source.
- Values are raw observations: not validated, and without model data.

Supported parameters: `parameters`, `units`, `timezone`, `sources`.

#### Hourly, Daily and Monthly Data

```
GET /stations/{id}/hourly
GET /stations/{id}/daily
GET /stations/{id}/monthly
```

| Parameter  | Description                                    |
| ---------- | ---------------------------------------------- |
| `start`    | Start of the period (see [Dates and times](#dates-and-times)) |
| `end`      | End of the period, inclusive                   |
| `timezone` | Hourly only: IANA time zone, e.g. `Europe/Berlin`; default `UTC` |

Plus the [common parameters](#common-parameters-for-data-endpoints).

Hourly data of the last three days is completed with real-time observations (the library's default providers for `ms.hourly()` are `[Provider.HOURLY, Provider.OBSERVATIONS]`). Validated hourly data takes precedence; observations only fill the gaps.

#### Climate Normals

```
GET /stations/{id}/normals
```

| Parameter | Description                   |
| --------- | ----------------------------- |
| `start`   | Start year                    |
| `end`     | End year                      |

Plus `parameters` and `units`.

- **Default period:** the default reference period of the Meteostat Python library (currently 1991–2020).
- **Custom periods:** any `start`/`end` range is allowed, subject to a configurable minimum length (e.g. 10 years). Below the minimum, `data` is empty.
- **`meta`:** includes the `period` actually used and its `completeness`.

### Points

Weather data for any location, computed from nearby weather stations.

All point endpoints take:

| Parameter   | Description                                                                 |
| ----------- | --------------------------------------------------------------------------- |
| `lat`       | Latitude                                                                    |
| `lon`       | Longitude                                                                   |
| `elevation` | Optional elevation in meters. Without it, temperatures are not adjusted for height differences (no lapse rate adjustment). |

```
GET /point/latest
GET /point/hourly
GET /point/daily
GET /point/monthly
GET /point/normals
```

The other parameters match the corresponding station endpoints.

- **Hourly, daily, monthly and normals:**
  - nearby stations are interpolated using the library's [interpolation](https://meteostat.net/docs/python/interpolation);
  - the settings (radius, number of stations, thresholds) are fixed in the Meteostat API and configurable.
- **Latest:**
  - no interpolation;
  - uses the nearest station within the radius that has data within the maximum age, and takes all values from that station.
  - The observations file covers all stations and is kept in memory by the library, so checking several nearby stations is cheap.

`meta.stations` lists the stations used, with their distance.

### Meta Information

```
GET /parameters
GET /providers
```

- `/parameters` lists every meteorological parameter with name, unit, data type and the granularities that offer it. This defines the allowed values for `parameters`.
- `/providers` lists data providers with name, license and coverage.

## Configuration

The Meteostat API is configured through environment variables with the prefix `MS_API_`, e.g.:

| Variable                          | Default | Description                              |
| --------------------------------- | ------- | ---------------------------------------- |
| `MS_API_HOURLY_MAX_DAYS`       | `30`    | Maximum date range for hourly data       |
| `MS_API_DAILY_MAX_DAYS`        | `3650`  | Maximum date range for daily data        |
| `MS_API_LATEST_MAX_AGE`        | `10800` | Maximum age of `/latest` values in seconds (at most 3 days, the period covered by the observations file) |
| `MS_API_NORMALS_MIN_YEARS`     | `10`    | Minimum length of normals periods        |

Point settings (radius, number of stations, interpolation thresholds) are configured the same way. The Meteostat Python library is configured through its own `MS_` variables, e.g. `MS_OBSERVATIONS_TTL` (how long the observations file is kept, default 10 minutes) and `MS_USER_AGENT`.

## Independent & Stateless

Anyone can start a fresh container and it works, without configuration or external state.

- **Data source:** all data and meta data come from the [Meteostat Python library](https://meteostat.net/docs/python) and the [underlying datasets](https://meteostat.net/docs/data). The Meteostat API doesn't depend on their file formats.
- **Caching:** caches are local to each instance and can be deleted at any time.
- **Network:** the container needs outbound access to `data.meteostat.net`.
- **Startup:** the stations and inventory Parquet files are downloaded at startup (about 3 s in total). The readiness check (`GET /health`) only reports `ok` once they're available.
- **Concurrency:** the Meteostat API never changes the library's global configuration per request. Per-request options use per-call arguments (e.g. `model=`) or `ms.config.override(...)`, which is local to the current thread or asyncio task. Several workers can share one cache directory, because the library writes cache files atomically.

### Station meta data

Station meta data and inventories come from the library's Parquet files (`ms.stations()`, `ms.station()`, `ms.nearby()`, `ms.inventory()`). No separate stations database is needed.

The `StationSource` default implementation keeps both DataFrames in process memory and reloads them when the library's TTL expires (`MS_STATIONS_PARQUET_TTL`, `MS_INVENTORY_PARQUET_TTL`). The library itself reads its pickled cache file on every call, which costs a few milliseconds (10 ms for the 16 MB inventory). Benchmark with Meteostat 2.3.0 (15,735 stations, 766,540 inventory rows; Apple Silicon, median of repeated calls):

| Operation                                    | Library call (disk cache) | In memory | Legacy SQLite `stations.db` |
| -------------------------------------------- | ------------------------- | --------- | --------------------------- |
| Download and parse (cold)                    | 2.5 s stations, 0.3 s inventory | –   | 5.4 s (68 MB)               |
| Station by ID                                | 2.6 ms                    | 0.04 ms   | 4.2 ms                      |
| Nearby stations (50 km, 10 results)          | 3.0 ms                    | 0.6 ms    | 27.8 ms                     |
| Inventory of one station                     | 10.0 ms                   | 0.04 ms   | –                           |
| Search `q` (all names, WMO, ICAO)            | –                         | 1.0 ms    | –                           |
| Filter by `country`, `wmo` or `icao`         | –                         | < 1 ms    | –                           |
| Latest observations (`Provider.OBSERVATIONS`)| 12.7 ms                   | –         | –                           |

Memory per worker: about 4 MB for stations, 16 MB for the inventory and 55 MB for the observations file (595,050 rows, 5,416 stations).

Every station query takes less than a network round trip to a database server, so a separate stations database (in the Meteostat API or in `api-internal`) wouldn't make lookups faster.

## Extendability

This folder provides a "raw" version of the Meteostat API, without authentication, rate limiting or custom endpoints. It is published as a Docker image (`ghcr.io/meteostat/api`). The code inside the image is an importable package with an app factory (`create_app()`), so images built on top of it can add routes, middleware and data sources:

```dockerfile
FROM ghcr.io/meteostat/api:1.2
COPY internal/ /app/internal/
CMD ["uvicorn", "internal.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

### Data sources

Route handlers never call the library directly. They read data through small interfaces, provided as FastAPI dependencies:

| Interface           | Used for                                             |
| ------------------- | ---------------------------------------------------- |
| `StationSource`     | Station list and search, lookup, nearby, inventory   |
| `ObservationSource` | Latest observations                                  |
| `TimeSeriesSource`  | Hourly, daily, monthly data and normals              |

The default implementations use the library. Extensions can replace them:

```python
from meteostat_api import create_app
from meteostat_api.sources import get_station_source

app = create_app()
app.dependency_overrides[get_station_source] = MyStationSource
```

Point endpoints get their nearby stations through `StationSource`, so they use a replaced implementation automatically.

## Internal Use

Meteostat uses the Meteostat API internally to provide weather data services. A separate repository, `api-internal`, builds on the Docker image and adds:

- authentication and rate limiting (the API is offered through RapidAPI);
- the legacy API (v1) under `/v1/...`;
  - `units=scientific` is mapped to `si`;
  - `freq` (aggregation) is no longer supported;
- custom endpoints under their own prefix (e.g. `/internal/...`);
- the same data sources as everyone else. Benchmarks showed that the library's Parquet-based station meta data is fast enough (see [Station meta data](#station-meta-data)), so `api-internal` doesn't read station meta data from Meteostat's MariaDB. The [data source](#data-sources) overrides remain available, e.g. if `/latest` ever needs fresher data than the observations file (regenerated every few minutes).

Third-party users must be able to use all features without access to the internal database.

## MCP Server

Meteostat plans to provide an MCP server for agent-based access to weather data. The HTTP API and the MCP server share one service layer (validation, limits, response formatting), so both expose the same functionality with the same behavior.

## Python Library

The Meteostat API requires Meteostat Python 2.3 or later, which provides:

- **Per-call and scoped settings:** a `model=` argument on all time series functions, and `ms.config.override(...)` for everything else. Overrides are kept in context variables, so they are isolated per thread and asyncio task.
- **User agent:** `config.user_agent` (`MS_USER_AGENT`) is sent with every request, e.g. `meteostat-api/<version>`.
- **Real-time observations:** `Provider.OBSERVATIONS`, an hourly provider based on the observations file. `ms.hourly()` uses it by default for the last three days.
- **Normals:** the default reference period of `ms.normals()` is 1991–2020.
- **Safe file downloads:** cache files are written to a temporary file and then atomically renamed, so several API workers can share a cache.
- **Parquet meta data:** `ms.stations()` (all stations, including names in all languages and identifiers), `ms.station()`, `ms.nearby()` and `ms.inventory()`. The SQLite-based `ms.stations.meta()`, `.nearby()`, `.query()` and `.inventory()` are deprecated and not used.

## Development

The Meteostat API lives in the `api/` folder of the [Meteostat monorepo](https://github.com/meteostat/meteostat).

```sh
cd api
poetry install
poetry run uvicorn meteostat_api.main:app --reload
poetry run pytest
```

It depends on the released `meteostat` package from PyPI. To develop against the library in `../python`, run `poetry run pip install -e ../python`.

Build and run the Docker image:

```sh
docker build -t meteostat-api api
docker run --rm -p 8080:8080 meteostat-api
```

## Releases

Releases are created by [release-please](https://github.com/googleapis/release-please) from [Conventional Commits](https://www.conventionalcommits.org) that touch `api/`. Merging the API release PR creates the tag `api-v<version>` and publishes `ghcr.io/meteostat/api:<version>` and `:<major>.<minor>`.
