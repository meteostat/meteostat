---
title: meteostat.inventory | API Reference | Python Library
sidebar_label: ms.inventory
sidebar_position: 15
---

# meteostat.inventory

Check which data is available for weather stations.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/inventory.py)

The inventory is read from the Meteostat inventory Parquet file, which is cached locally (see
[`inventory_parquet_ttl`](./meteostat.config.md#properties)).

## Parameters

| Parameter   | Description                                    | Data Type                                             | Default Value         |
| ----------- | ---------------------------------------------- | ----------------------------------------------------- | --------------------- |
| `station`   | The Meteostat ID(s) of the weather station(s)  | `str`, `List[str]` or `None`                          | `None` (all stations) |
| `providers` | Only include these data providers              | [`List[Provider]`](./meteostat.Provider.md) or `None` | `None` (all)          |

## Returns

[`Inventory`](./meteostat.Inventory.md)

## Example

```python
import meteostat as ms

STATION = '71624'  # Toronto Pearson International Airport

# highlight-next-line
inventory = ms.inventory(STATION)

print(f"Data available from {inventory.start} to {inventory.end}.")
print(f"Available parameters: {inventory.parameters}")
```
