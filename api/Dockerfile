FROM python:3.13-slim AS builder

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

FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PATH="/opt/venv/bin:$PATH"

COPY --from=builder /opt/venv /opt/venv

RUN useradd --create-home meteostat
USER meteostat

EXPOSE 8080
CMD ["uvicorn", "meteostat_api.main:app", "--host", "0.0.0.0", "--port", "8080"]
