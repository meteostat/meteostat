FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1

WORKDIR /app

COPY pyproject.toml README.md LICENSE ./
COPY meteostat_api/ meteostat_api/
RUN pip install --no-cache-dir .

RUN useradd --create-home meteostat
USER meteostat

EXPOSE 8080
CMD ["uvicorn", "meteostat_api.main:app", "--host", "0.0.0.0", "--port", "8080"]
