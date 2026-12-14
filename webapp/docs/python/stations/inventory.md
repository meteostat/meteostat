---
title: Inventory | Weather Stations | Python Library
sidebar_label: Inventory
sidebar_position: 3
---

# Inventory

You can check the data availability for a specific weather station using the [`inventory`](../api/meteostat.inventory-function.md) function. It retrieves information about the time range for which data is available at the specified station. Inventory data is both provider and parameter specific, allowing you to see exactly what data can be accessed.

## 🚀 Example {#example}

```python
import meteostat as ms

STATION = '71624'  # Toronto Pearson International Airport

# Get station inventory
inventory = ms.inventory(STATION)

print(f"Data available from {inventory.start} to {inventory.end}.")
```

This is the output you would get, depending on when you run the code:

```
Data available from 1937-11-01 to 2026-12-17.
```

The end date can be in the future: the inventory includes forecasts (e.g. DWD MOSMIX).

## 🔎 Details per Provider {#details}

The inventory's DataFrame lists the period and completeness (in percent) of each parameter per provider. Use `providers` to only include specific providers:

```python
import meteostat as ms

inventory = ms.inventory('71624', providers=[ms.Provider.DAILY])

print(inventory.df)
```

```
                                start        end  completeness
station provider parameter
71624   daily    cldc      2013-01-01 2026-11-29            41
                 prcp      2013-01-01 2026-12-01           100
                 pres      2013-01-01 2026-11-29            99
                 rhum      2013-01-01 2026-11-29           100
                 snwd      2013-01-01 2026-04-07            27
                 temp      2013-01-01 2026-12-01           100
                 tmax      2013-01-01 2026-12-01           100
                 tmin      2013-01-01 2026-12-01           100
                 wpgt      2013-06-13 2026-11-30            91
                 wspd      2013-01-01 2026-11-29           100
```

## 🔍 API {#api}

[`meteostat.inventory`](../api/meteostat.inventory-function.md)
