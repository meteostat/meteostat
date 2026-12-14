---
title: Weather Stations | Python Library
sidebar_label: Overview
id: python-stations-overview
slug: /python/stations
sidebar_position: 1
---

# Weather Stations

Weather stations are the primary source of meteorological data for Meteostat. The Meteostat Python library provides access to a comprehensive database of weather stations worldwide, allowing users to retrieve station metadata and search for stations based on various criteria.

:::info
[`ms.station`](../api/meteostat.station-function.md), [`ms.stations`](../api/meteostat.stations.md) and [`ms.nearby`](../api/meteostat.nearby.md) read the Meteostat [weather stations](/data/weather-stations) Parquet file, [`ms.inventory`](../api/meteostat.inventory-function.md) reads the inventory Parquet file. Both files are downloaded on first use and cached locally.
:::

## 🚀 Example {#example}

::::::tabs
:::::tab{label="Meta Data" value="meta" default}

You can easily retrieve metadata for a specific weather station using its unique identifier:

```python
import meteostat as ms

station = ms.station('72503')  # LaGuardia Airport

print(station)
```

Learn more about station metadata in the [Meta Data](meta.md) chapter.

:::::
:::::tab{label="Nearby Stations" value="nearby"}

To find weather stations near a specific geographical point, use the `nearby` function:

```python
import meteostat as ms

POINT = ms.Point(50.1155, 8.6842, 113)  # Try with your location

# Get nearby weather stations
stations = ms.nearby(POINT, limit=4)

print(stations[['name', 'distance']])
```

Learn more about finding nearby stations in the [Nearby Stations](nearby.md) chapter.

:::::
:::::tab{label="Inventory Data" value="inventory"}

You can check the data availability for a specific weather station using the `inventory` function:

```python
import meteostat as ms

STATION = '71624'  # Toronto Pearson International Airport

# Get station inventory
inventory = ms.inventory(STATION)

print(f"Data available from {inventory.start} to {inventory.end}.")
```

Learn more about station inventory in the [Inventory](inventory.md) chapter.

:::::
:::::tab{label="Station List" value="list"}

To search all weather stations, get them as a DataFrame and filter it with pandas:

```python
import meteostat as ms

stations = ms.stations()

# All stations in Germany with a WMO ID
stations = stations[(stations['country'] == 'DE') & stations['identifiers_wmo'].notna()]

print(stations[['name', 'identifiers_wmo']])
```

Learn more about the station list in the [Station List](list.md) chapter.

:::::
::::::

## 👀 Learn More {#learn-more}

::doc-cards
