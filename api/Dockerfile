FROM python:3.13.18-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f AS builder

ENV PYTHONDONTWRITEBYTECODE=1 \
    PIP_NO_CACHE_DIR=1 \
    POETRY_VIRTUALENVS_CREATE=false \
    POETRY_NO_INTERACTION=1 \
    VIRTUAL_ENV=/opt/venv \
    PATH="/opt/venv/bin:$PATH"

RUN pip install "poetry>=2,<3" && python -m venv /opt/venv

WORKDIR /app

# Install the locked runtime dependencies first, so this layer is cached
# until pyproject.toml or poetry.lock change
COPY pyproject.toml poetry.lock ./
RUN poetry install --only main --no-root

COPY README.md LICENSE ./
COPY meteostat_api/ meteostat_api/
RUN pip install --no-deps .

FROM python:3.13.18-slim@sha256:8ecf205d1da0963036b80808e1d91b2a92c6eb305ecf9e663b5b4934e33d0f1f

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH" \
    MS_CACHE_DIRECTORY=/cache

# Return freed memory to the system. Requests run in a thread pool, and glibc
# keeps the memory freed by large DataFrames in per-thread arenas, so memory
# would stay at several times of what's in use. Two arenas, and fixed instead
# of growing thresholds (bytes) for trimming and for using mmap.
ENV MALLOC_ARENA_MAX=2 \
    MALLOC_TRIM_THRESHOLD_=131072 \
    MALLOC_MMAP_THRESHOLD_=131072

COPY --from=builder /opt/venv /opt/venv

# The library's cache. Mount a volume to share it between containers or
# keep it across restarts; it can be deleted at any time.
RUN useradd --create-home meteostat \
    && mkdir -p /cache \
    && chown meteostat:meteostat /cache
VOLUME /cache

USER meteostat
WORKDIR /app

EXPOSE 8080

# Readiness: /health returns 200 once stations and inventory are loaded
HEALTHCHECK --interval=10s --timeout=3s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import sys, urllib.request; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8080/health', timeout=2).status == 200 else 1)"]

CMD ["uvicorn", "meteostat_api.main:app", "--host", "0.0.0.0", "--port", "8080"]
