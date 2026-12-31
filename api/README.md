# Meteostat API

RESTful JSON API and [MCP server](#mcp-server) for historical weather and climate data, based on the [Meteostat Python library](../python).

> [!WARNING]
> The Meteostat API is still under construction. Endpoints, parameters and responses may change without notice, so don't use it in production yet. For production use, please use the [Meteostat JSON API on RapidAPI](https://rapidapi.com/meteostat/api/meteostat).

- Weather stations: search, meta data, inventory
- Hourly, daily, monthly and annual data, climate normals, for weather stations and for any location (interpolated from nearby stations)
- JSON, metric/SI/imperial units, RFC 9457 errors, `Cache-Control` headers
- OpenAPI docs at `/docs` (Swagger UI), `/redoc` and `/openapi.json`

## Quick start

```sh
docker run --rm -p 8080:8080 -v meteostat-cache:/cache meteostat/api:0.1
curl "http://localhost:8080/stations/10637/daily?start=2024-07-01&end=2024-07-07"
```

The container is ready once `GET /health` returns `200`, usually after a few seconds. Connect an MCP client to `http://localhost:8080/mcp`, e.g. Claude Code:

```sh
claude mcp add --transport http meteostat http://localhost:8080/mcp
```

## Conventions

### Errors

All errors use [RFC 9457](https://www.rfc-editor.org/rfc/rfc9457) problem details (`application/problem+json`):

```json
{
  "type": "about:blank",
  "title": "Bad Request",
  "status": 400,
  "detail": "Invalid unit system 'scientific'. Allowed values: si, metric, imperial",
  "invalid_params": [{ "name": "units", "reason": "Invalid unit system 'scientific'. Allowed values: si, metric, imperial" }]
}
```

- Invalid parameters return `400`, with `invalid_params`.
- Unknown resources return `404`.
- `500` responses never contain exception details.

### Response format

Successful responses are JSON objects with two keys, `meta` and `data`:

```json
{
  "meta": {},
  "data": []
}
```

- Unknown resources (e.g. an unknown station) return `404`.
- A valid request without data in the requested range returns `200` with `data: []`.

Data endpoints include the following in `meta`:

| Key           | Description                                                                 |
| ------------- | --------------------------------------------------------------------------- |
| `units`       | Unit of each returned parameter, e.g. `{"temp": "°C", "prcp": "mm"}`       |
| `attribution` | Attribution text for all providers that contributed to the response         |
| `licenses`    | Licenses of these providers, e.g. `[{"name": "CC BY 4.0", "url": "…", "commercial": true}]` |

### Dates and times

| Granularity | `start` / `end` format    | Output format (`time`)                                          |
| ----------- | ------------------------- | --------------------------------------------------------------- |
| hourly      | ISO 8601 date or datetime | ISO 8601 datetime with offset, e.g. `2024-01-01T13:00:00+01:00` |
| daily       | `YYYY-MM-DD`              | `YYYY-MM-DD`                                                    |
| monthly     | `YYYY-MM`                 | `YYYY-MM`                                                       |
| annual      | `YYYY`                    | `YYYY`                                                          |
| normals     | `YYYY`                    | Month (`1`–`12`)                                                |

- `end` is inclusive.
- For hourly data, `start` and `end` are read in the requested `timezone` (default `UTC`), unless they have an offset, and output is converted to it.
- `start` and `end` are required for hourly and daily data, and limited to `MS_API_HOURLY_MAX_DAYS` and `MS_API_DAILY_MAX_DAYS` (see [Configuration](#configuration)).

### Common parameters for data endpoints

| Parameter    | Description                                                                                               |
| ------------ | --------------------------------------------------------------------------------------------------------- |
| `parameters` | Comma-separated list of meteorological parameters, e.g. `temp,prcp`. Allowed values and default: the granularity's parameters (see `GET /parameters`). The hourly dew point (`dwpt`) is only returned on request. `time` is always included. |
| `units`      | Unit system: `metric` (default), `si` or `imperial`.                                                      |
| `model`      | Include model data (`true`, default) or not (`false`).                                                    |
| `sources`    | If `true`, each row includes a `sources` object with the provider of each value.                         |
| `normals`    | If `true`, each row is compared with the climate normals: it includes the objects `normals` and `anomalies` (difference from the normal). |

Example row with `sources=true`:

```json
{"time": "2024-01-01T12:00:00+00:00", "temp": 3.1, "prcp": 0.2,
 "sources": {"temp": "metar", "prcp": "dwd_hourly"}}
```

Example row with `normals=true`:

```json
{"time": "2024-07", "temp": 20.6, "prcp": 78.1,
 "normals": {"temp": 20.5, "prcp": 63.5}, "anomalies": {"temp": 0.1, "prcp": 14.6}}
```

- The normals are those of the latest reference period with enough data, `meta.normals_period` (`null` if there are none).
- Only parameters with climate normals are compared, except for the absolute extremes `txmn` and `txmx`.
- For hourly and daily data, normals are interpolated between the middles of the months. For precipitation and sunshine duration, they are the share of an hour or day. Normals don't include the diurnal cycle.

### Caching

Responses include `Cache-Control` headers based on the granularity and on how recent the requested data is:

| Response                                   | `max-age`                         |
| ------------------------------------------ | --------------------------------- |
| `/parameters`, `/providers`, stations      | 1 day                             |
| Inventory                                  | 6 hours                           |
| Hourly data (until the last 3 days / last 5 weeks / older) | 10 minutes / 1 hour / 1 day |
| Daily data (until the last 3 days / last 5 weeks / older)  | 1 hour / 6 hours / 1 day    |
| Monthly data (open-ended or recent / older) | 6 hours / 1 day                  |
| Annual data                                | 1 day                             |
| Climate normals, trends, reference stations | 7 days                           |
| Errors and `/health`                       | `no-store`                        |

### HEAD requests

All `GET` endpoints also support `HEAD`, which returns the same status and headers without the body.

## Endpoints

### Weather Stations

#### List and Search Stations

```
GET /stations
```

| Parameter | Description                                                                                  |
| --------- | -------------------------------------------------------------------------------------------- |
| `q`       | Search term, matched against station names in all languages (case and accent insensitive), WMO and ICAO IDs |
| `country` | ISO 3166-1 alpha-2 country code                                                              |
| `region`  | ISO 3166-2 region code (e.g. `DE-HE`) or its subdivision part (e.g. `HE`)                    |
| `wmo`     | WMO station ID                                                                               |
| `icao`    | ICAO airport code                                                                            |
| `lat`     | Latitude; requires `lon`                                                                     |
| `lon`     | Longitude; requires `lat`                                                                    |
| `radius`  | Search radius in meters; requires `lat` and `lon`                                            |
| `limit`   | Number of results; default `10`, maximum `100`                                               |
| `offset`  | Number of results to skip                                                                    |
| `fields`  | Comma-separated list of fields to include                                                    |

- Search by either `q`, `wmo`, `icao` or `lat`/`lon`. Combining them returns `400`, as the results would be misleading: for example, a search term with coordinates would find stations with a matching name at any distance.
- `country` and `region` can be added to any search, or used on their own. An ISO 3166-2 `region` must be in the given `country`.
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

Station IDs are case-sensitive. `name` is the English name, `names` an object with the names in other languages (ISO 639-1 codes, e.g. `{"de": "Frankfurt Flughafen"}`). Unknown stations return `404`.

#### Station Inventory

```
GET /stations/{id}/inventory
```

Data availability per provider and parameter, one object per row of the library's inventory:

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
- Rows are sorted by `provider` and `parameter`.
- `start` and `end` are dates (`YYYY-MM-DD`), `completeness` is a percentage (`0`–`100`).

#### Hourly, Daily, Monthly and Annual Data

```
GET /stations/{id}/hourly
GET /stations/{id}/daily
GET /stations/{id}/monthly
GET /stations/{id}/annual
```

| Parameter  | Description                                                      |
| ---------- | ---------------------------------------------------------------- |
| `start`    | Start of the period (see [Dates and times](#dates-and-times))    |
| `end`      | End of the period, inclusive                                     |
| `timezone` | Hourly only: IANA time zone, e.g. `Europe/Berlin`; default `UTC` |

Plus the [common parameters](#common-parameters-for-data-endpoints). `start` and `end` are optional for monthly and annual data.

Annual data is aggregated from monthly data: the mean of the monthly temperatures and air pressure, the total precipitation and sunshine duration, and the absolute temperature extremes. A year only has a value for a parameter if all twelve months do, so the current year is not included.

Hourly data of the last three days is completed with real-time observations (the library's default providers for `ms.hourly()`). Validated hourly data takes precedence; observations only fill the gaps.

#### Climate Normals

```
GET /stations/{id}/normals
```

| Parameter | Description |
| --------- | ----------- |
| `start`   | Start year  |
| `end`     | End year    |

Plus `parameters`, `units` and `model`. One row per month.

- **Default period:** the latest reference period with enough data, as in the Meteostat Python library: 1991–2020 or, e.g. for closed stations, an earlier one (down to 1881–1910).
- **Custom periods:** `start` and `end` together, at least `MS_API_NORMALS_MIN_YEARS` long. Shorter periods return no data.
- **`meta`:** includes the `period` actually used and its `completeness` (share of available monthly values in percent), and `climate`, the Köppen–Geiger climate class (`null` without temperature and precipitation for all months, both have to be requested).

#### Trends

```
GET /stations/{id}/trends
```

The linear trends of a station's annual data. Takes `start` and `end` (`YYYY`), `parameters`, `units` and `model`. One object per parameter with at least 30 years of data:

```json
{
  "meta": {
    "units": { "temp": "°C" },
    "attribution": "Meteostat, Deutscher Wetterdienst",
    "licenses": [{ "name": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/", "commercial": true }]
  },
  "data": [
    { "parameter": "temp", "start": 1970, "end": 2025, "slope": 0.46, "start_value": 9.4, "end_value": 11.9, "significant": true }
  ]
}
```

- `slope` is the change per decade, `start_value` and `end_value` are the values of the trend line in the first and last year.
- `significant` tells whether the trend is distinguishable from random variations (about 95 %), see [`ms.trend()`](https://meteostat.net/docs/python/api/meteostat.trend).

#### Reference Station

```
GET /stations/{id}/reference
```

A nearby station with a long record, for stations whose own record is too short for comparisons over time. See [Points](#points).

### Points

Weather data for any location, computed from nearby weather stations.

```
GET /point/hourly
GET /point/daily
GET /point/monthly
GET /point/annual
GET /point/normals
```

The stations which a location is computed from change over the years, which can look like warming or cooling. For long-term trends, use the annual data of a single station with a long record instead.

All point endpoints take:

| Parameter   | Description                                                                 |
| ----------- | --------------------------------------------------------------------------- |
| `lat`       | Latitude (required)                                                         |
| `lon`       | Longitude (required)                                                        |
| `elevation` | Optional elevation in meters. Without it, temperatures are not adjusted for height differences (no lapse rate adjustment). |

The other parameters match the corresponding station endpoints.

- Coordinates are rounded to 3 decimal places (~110 m) *before* computing, so that nearly identical coordinates return identical results. `meta.location` contains the rounded coordinates.
- **Stations:** the stations within `MS_API_POINT_RADIUS` are checked nearest first, as many at a time as are still needed, until `MS_API_POINT_STATIONS` of them have data for the requested period. At most `MS_API_POINT_CANDIDATES` stations are checked. Fewer stations are used if there aren't enough within the radius. If none has data, `data` is empty. This works the same for all point endpoints.
- The stations are interpolated using the library's [interpolation](https://meteostat.net/docs/python/interpolation), with the settings from the [configuration](#configuration).
- `meta.stations` lists the stations used, with their distance in meters.
- With `normals=true`, the climate normals come from the nearest stations which have both normals and data. If these are others than those of the data, the normals are adjusted by the difference between them (see [`ms.anomalies()`](https://meteostat.net/docs/python/api/meteostat.anomalies)). Precipitation and sunshine duration need about a year of data for this: for shorter periods, their normals are less reliable in the mountains.

#### Reference Station

```
GET /point/reference
```

Which stations contribute to interpolated data changes over the decades, which looks like warming or cooling. This endpoint finds the station whose data should be used for trends, records and other comparisons over time instead. `data` is a station (including `distance`), or `null` if there is none within `MS_API_POINT_RADIUS`. It's the closest station which has at least 30 years of measured temperatures, covers 1991–2020 (24 years or more), is still active, and is at most 500 m higher or lower (100 m of elevation difference count as 10 km). Takes `lat`, `lon` and `elevation`.

### Meta Information

```
GET /parameters
GET /providers
```

- `/parameters` lists every meteorological parameter with name, unit and data type, once per granularity that offers it (names and data types can differ, e.g. daily `temp` is the mean temperature). This defines the allowed values of `parameters` per granularity. Takes `units` (`metric`, `si` or `imperial`).
- `/providers` lists the data providers with name, license, data quality grade (`record`, `observation`, `analysis` or `forecast`; analysis and forecast are model data) and coverage (period and countries).

### Health

```
GET /health
```

Readiness check. Returns `200` with `{"status": "ok"}` once the instance can serve requests, and `503` with `{"status": "starting"}` while it loads the weather stations and their inventory at startup.

## MCP Server

The Meteostat API also serves an [MCP](https://modelcontextprotocol.io) server, built with [FastMCP](https://gofastmcp.com), at `/mcp` (Streamable HTTP, stateless). It runs in the same process as the HTTP API and can be turned off with `MS_API_MCP=false`.

The tools are written by hand on top of the same core as the HTTP API and return the same `meta`/`data` structure (as structured content, with an output schema):

| Tool              | HTTP equivalent                                      |
| ----------------- | ---------------------------------------------------- |
| `find_stations`   | `GET /stations`                                      |
| `get_station`     | `GET /stations/{id}` and `/stations/{id}/inventory`  |
| `get_weather`     | `GET /stations/{id}/{hourly,daily,monthly,annual}`, `GET /point/{hourly,daily,monthly,annual}` |
| `get_climate_normals` | `GET /stations/{id}/normals`, `GET /point/normals` |
| `list_parameters` | `GET /parameters`                                    |
| `list_providers`  | `GET /providers`                                     |

Tools that work for stations and points take either `station` or `lat`/`lon` (and optionally `elevation`), and `get_weather` takes a `granularity`. Lists (e.g. `parameters`, `fields`) are JSON arrays instead of comma-separated strings. Tests check that every tool returns the same result as its HTTP equivalent, including errors.

Errors are returned as tool errors with the same `detail` text as the HTTP API. Unexpected errors never expose exception details.

## Configuration

The Meteostat API is configured through environment variables with the prefix `MS_API_`:

| Variable                   | Default | Description                              |
| -------------------------- | ------- | ---------------------------------------- |
| `MS_API_HOURLY_MAX_DAYS`   | `30`    | Maximum date range for hourly data       |
| `MS_API_DAILY_MAX_DAYS`    | `3660`  | Maximum date range for daily data        |
| `MS_API_NORMALS_MIN_YEARS` | `10`    | Minimum length of normals periods        |
| `MS_API_POINT_RADIUS`      | `100000` | Radius for the stations of point data in meters |
| `MS_API_POINT_STATIONS`    | `10`    | Number of stations interpolated for point data: the nearest ones within the radius that have data. At most `10`, unless the library's `MS_BLOCK_LARGE_REQUESTS` is `false` |
| `MS_API_POINT_CANDIDATES`  | `30`    | Maximum number of stations within the radius checked for data, nearest first |
| `MS_API_POINT_ELEVATION_WEIGHT` | `300` | Interpolation: weight of the elevation difference in the effective distance |
| `MS_API_POINT_POWER`       | `1.5`   | Interpolation: power of the distance weights |
| `MS_API_POINT_LAPSE_RATE`  | `6.5`   | Interpolation: temperature lapse rate in °C per 1000 m |
| `MS_API_MCP`               | `true`  | Serve the MCP server at `/mcp`           |

The Meteostat Python library is configured through its own `MS_` variables, e.g. `MS_CACHE_DIRECTORY`. Its requests are identified as `meteostat-api/<version>`, unless `MS_USER_AGENT` is set.

## Usage

The package `meteostat_api` provides an app factory, `create_app()`, which returns a FastAPI application. The ASGI entry point is `meteostat_api.main:app`.

```python
from meteostat_api import create_app

app = create_app()
```

### Data sources

Neither the HTTP routes nor the MCP tools call the Meteostat Python library directly. The core reads all data through small interfaces (`meteostat_api.sources`):

| Interface           | Used for                                           |
| ------------------- | -------------------------------------------------- |
| `StationSource`     | Station list and search, lookup, nearby, inventory |
| `TimeSeriesSource`  | Hourly, daily, monthly, annual data and climate normals |
| `ClimateSource`     | Trends and stations with long records              |

A `TimeSeriesSource` gets `start` and `end` as `None` for climate normals without a period and returns the period it chose as `normals_period`.

The default implementations use the library. The `StationSource` keeps the library's stations and inventory DataFrames in memory and reloads them in the background when the library's TTLs (`MS_STATIONS_PARQUET_TTL`, `MS_INVENTORY_PARQUET_TTL`) expire. Extensions can replace any of them when creating the app:

```python
from meteostat_api import create_app
from meteostat_api.sources import Sources

app = create_app(sources=Sources(stations=MyStationSource()))
```

The sources are passed to `create_app()` rather than replaced through FastAPI's `app.dependency_overrides`, which don't apply to MCP tools. Both interfaces get them from the same object, so a replaced source applies to both. Sources with a `load()` method are loaded in the background at startup.

## Extensions

The Meteostat API can be extended, e.g. with authentication, rate limiting, additional routes or tools, or other data sources. `create_app()` returns a regular FastAPI app with the MCP server at `app.state.mcp` (a `FastMCP` instance, `None` with `MS_API_MCP=false`):

```python
# my_api/main.py
from fastapi import Request

from meteostat_api import create_app
from meteostat_api.sources import Sources

app = create_app(sources=Sources(stations=MyStationSource()))


@app.middleware("http")
async def authenticate(request: Request, call_next):
    # Applies to the HTTP API and the MCP server
    ...
    return await call_next(request)


@app.get("/status")
def status() -> dict:
    return {"ok": True}


@app.state.mcp.tool
def my_tool(station: str) -> str:
    """Describe the tool for LLMs"""
    ...
```

Routes and tools added after `create_app()` are included in the OpenAPI schema and the MCP tool list. The app's state also has `context` (`meteostat_api.core.context.Context`), `settings` and `sources`, so extensions can reuse the core:

```python
from meteostat_api.core.stations import get_station

station = get_station(app.state.context, "10637")
```

Extensions are best built on top of the Docker image:

```dockerfile
FROM meteostat/api:0.1

COPY my_api/ /app/my_api/
CMD ["uvicorn", "my_api.main:app", "--host", "0.0.0.0", "--port", "8080"]
```

Install additional dependencies with `pip install` before switching to the image's user (`USER root`, then `USER meteostat`).

## Development

The Meteostat API lives in the `api/` folder of the [Meteostat monorepo](https://github.com/meteostat/meteostat). It requires Python 3.11 or later and the version of Meteostat Python given in `pyproject.toml`.

```sh
cd api
poetry install
poetry run uvicorn meteostat_api.main:app --reload
poetry run pytest
```

Unit tests run offline, with small extracts of the Meteostat datasets in `tests/data`. Integration tests in `tests/integration` run against the live data. They are excluded by default and run nightly in CI:

```sh
poetry run pytest -m integration
```

It depends on the released `meteostat` package from PyPI. To develop against the library in `../python`, run `poetry run pip install -e ../python`.

### Workers

The Meteostat API never changes the library's global configuration per request, and the library writes cache files atomically, so several workers can share one cache directory (`MS_CACHE_DIRECTORY`):

```sh
uvicorn meteostat_api.main:app --workers 4
```

Uvicorn also reads the number of workers from `WEB_CONCURRENCY`. Each worker keeps its own copy of the stations and inventory in memory and reports readiness on its own.

### Docker

Build and run the Docker image from the repository root:

```sh
docker build -t meteostat-api api
docker run --rm -p 8080:8080 -v meteostat-cache:/cache meteostat-api
```

The container serves the API on port 8080 as the unprivileged user `meteostat`:

- The library's cache is in the volume `/cache` (`MS_CACHE_DIRECTORY`), which can be shared between containers and kept across restarts.
- Docker's health check uses `/health`, so the container is `healthy` once it can serve requests.
- Set `WEB_CONCURRENCY` to run several workers in one container.
- The image sets `MALLOC_ARENA_MAX`, `MALLOC_TRIM_THRESHOLD_` and `MALLOC_MMAP_THRESHOLD_`, so that glibc returns memory freed after large requests to the system. Override them like any other environment variable.

## Releases

Releases are created by [release-please](https://github.com/googleapis/release-please) from [Conventional Commits](https://www.conventionalcommits.org) that touch `api/`. Merging the API release PR creates the tag `api-v<version>` and publishes the Docker image `meteostat/api:<version>` and `:<major>.<minor>` to [Docker Hub](https://hub.docker.com/r/meteostat/api) and the [GitHub Container Registry](https://github.com/meteostat/meteostat/pkgs/container/api) (`ghcr.io/meteostat/api`).
