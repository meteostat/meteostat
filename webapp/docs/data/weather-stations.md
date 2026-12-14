---
title: Weather Stations | Datasets
sidebar_label: Weather Stations
sidebar_position: 4
---

# Weather Stations

Meteostat operates an open directory of weather stations. The data is available on [GitHub](https://github.com/meteostat/weather-stations).

## 🗄️ Database {#database}

A SQLite database containing information about all weather stations, both metadata and inventory, is available for download:

```
https://data.meteostat.net/stations.db
```

### Tables

The database contains the following tables:

- `stations`: Metadata for all weather stations
- `names`: Names and alternative names for each weather station
- `identifiers`: External identifiers for each weather station
- `inventory`: Available data types and periods for each weather station

## 🧱 Parquet File {#parquet}

The metadata of all active weather stations is also available as a single **Parquet** file:

```
https://data.meteostat.net/stations.parquet
```

The file holds one row per weather station, sorted by ID, with the following columns:

| Column        | Type    | Description                                                           |
| :------------ | :------ | :-------------------------------------------------------------------- |
| `id`          | String  | Weather station ID                                                    |
| `name`        | String  | English name                                                          |
| `names`       | Map     | Names in other languages, keyed by language code (e.g. `names['de']`) |
| `country`     | String  | ISO 3166-1 alpha-2 country code                                       |
| `region`      | String  | Region code within the country (e.g. `HE` for Hesse)                  |
| `latitude`    | Float   | Latitude (WGS 84)                                                     |
| `longitude`   | Float   | Longitude (WGS 84)                                                    |
| `elevation`   | Integer | Elevation in meters                                                   |
| `timezone`    | String  | IANA time zone (e.g. `Europe/Berlin`)                                 |
| `identifiers` | Map     | External identifiers, keyed by type (e.g. `identifiers['icao']`)      |

Identifier keys include `wmo`, `icao`, `iata`, `national`, `ghcn`, `ghcnh`, `usaf`, `wban` and `mosmix`. New languages and identifier types are added to the maps without changing the schema.

Parquet readers can fetch only the columns they need via HTTP range requests. For example, to get the coordinates of all weather stations with [DuckDB](https://duckdb.org/):

```sql
SELECT id, latitude, longitude FROM 'https://data.meteostat.net/stations.parquet';
```

Use this file to add coordinates to the [bulk data](/data/bulk), which only contains station IDs.

## 📦 JSON Files {#json-files}

Individual weather station metadata is also available as JSON files. The files are organized in a directory structure based on the station identifier:

```
https://data.meteostat.net/stations/{station}.json
```

Please replace `{station}` with the actual station identifier (e.g., `10637`).

## 🤝 Contributing {#contributing}

You can contribute to this collection by submitting a pull request on [GitHub](https://github.com/meteostat/weather-stations).
