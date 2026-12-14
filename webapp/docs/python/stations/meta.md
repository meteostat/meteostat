---
title: Meta Data | Weather Stations | Python Library
sidebar_label: Meta Data
sidebar_position: 1
---

# Meta Data

Meteostat provides detailed metadata for each weather station in its database. This metadata includes information such as the station's name, location (latitude, longitude, elevation), country, and provider-specific identifiers. Metadata for individual stations can be accessed using the [`station`](../api/meteostat.station-function.md) function. It returns a [`Station`](../api/meteostat.Station.md) object containing all relevant metadata for the specified station, or `None` if there is no station with this ID.

## 🚀 Example {#example}

You can easily retrieve metadata for a specific weather station using its unique identifier:

```python
import meteostat as ms

station = ms.station('72503')  # LaGuardia Airport

print(station)
```

This is the output you would get:

```
Station(
    id='72503',
    name='LaGuardia Airport',
    country='US',
    region='NY',
    identifiers={
        'ghcn': 'USW00014732',
        'ghcnh': 'USW00014732',
        'iata': 'LGA',
        'icao': 'KLGA',
        'mosmix': '72503',
        'usaf': '725030',
        'wban': '14732',
        'wmo': '72503'
    },
    latitude=40.77917,
    longitude=-73.88,
    elevation=7,
    timezone='America/New_York'
)
```

## 🔍 API {#api}

[`meteostat.station`](../api/meteostat.station-function.md)
