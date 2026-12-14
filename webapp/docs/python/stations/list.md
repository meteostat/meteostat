---
title: Station List | Weather Stations | Python Library
sidebar_label: Station List
sidebar_position: 4
---

# Station List

[`ms.stations`](../api/meteostat.stations.md) returns all weather stations in the Meteostat database as a DataFrame, indexed by Meteostat ID. Filter it with pandas to find the stations you need.

## 🚀 Example {#example}

```python
import meteostat as ms

stations = ms.stations()

print(stations[['name', 'country', 'region', 'latitude', 'longitude', 'elevation', 'timezone']])
```

This is the output you would get (the list has more than 15,000 stations):

```
              name country region  latitude  longitude  elevation          timezone
id
00FAY  Holden Agdm      CA     AB   53.1900  -112.2500        688  America/Edmonton
00TG6  Athabasca 1      CA     AB   54.7200  -113.2900        515  America/Edmonton
01001    Jan Mayen      NO   None   70.9333    -8.6667         10       Europe/Oslo
01002     Grahuken      NO     21   79.7833    14.4667          0       Europe/Oslo
01003     Hornsund      NO   None   77.0000    15.5000         10       Europe/Oslo
...
```

## 🏷️ Names and Identifiers {#identifiers}

Names in other languages and the stations' identifiers have one column each: `names_<language>` (e.g. `names_de`) and `identifiers_<type>` (e.g. `identifiers_wmo`, `identifiers_icao` or `identifiers_national`). A missing name or identifier is a missing value, so you can filter on it:

```python
import meteostat as ms

stations = ms.stations()

# All stations in Germany with a national (DWD) ID
german = stations[(stations['country'] == 'DE') & stations['identifiers_national'].notna()]

print(german[['name', 'identifiers_national']])
```

```
                   name identifiers_national
id
02B5T          Hayingen                02072
06LCP          Berkheim                00384
07D7K   Meeder-ottowind                03220
0F6LV       Stadelhofen                04801
0M5UD  Gaildorf-hägenau                01538
...
```

The filtered DataFrame can be passed to [`ms.hourly`](../api/meteostat.hourly.md) and the other time series functions directly.

## 🔍 API {#api}

[`meteostat.stations`](../api/meteostat.stations.md)
