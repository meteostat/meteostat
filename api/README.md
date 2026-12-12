# Meteostat API

RESTful JSON API for historical weather and climate data, based on the [Meteostat Python library](../python).

> **Status:** Early development. The API doesn't serve weather data yet.

## Endpoints

### Health

```
GET /health
```

Readiness check. Returns `{"status": "ok"}` once the instance can serve requests, and `{"status": "starting"}` before that.

## Usage

The package `meteostat_api` provides an app factory, `create_app()`, which returns a FastAPI application. The ASGI entry point is `meteostat_api.main:app`.

```python
from meteostat_api import create_app

app = create_app()
```

## Development

The Meteostat API lives in the `api/` folder of the [Meteostat monorepo](https://github.com/meteostat/meteostat). It requires Python 3.11 or later and Meteostat Python 2.3 or later.

```sh
cd api
poetry install
poetry run uvicorn meteostat_api.main:app --reload
poetry run pytest
```

It depends on the released `meteostat` package from PyPI. To develop against the library in `../python`, run `poetry run pip install -e ../python`.

### Docker

Build and run the Docker image from the repository root:

```sh
docker build -t meteostat-api api
docker run --rm -p 8080:8080 meteostat-api
```

The container serves the API on port 8080.

## Releases

Releases are created by [release-please](https://github.com/googleapis/release-please) from [Conventional Commits](https://www.conventionalcommits.org) that touch `api/`. Merging the API release PR creates the tag `api-v<version>` and publishes the Docker image `ghcr.io/meteostat/api:<version>` and `:<major>.<minor>`.
