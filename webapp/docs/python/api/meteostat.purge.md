---
title: meteostat.purge | API Reference | Python Library
sidebar_label: ms.purge
sidebar_position: 29
---

# meteostat.purge

Delete stale files from the cache.

- **Type:** _Function_
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/core/cache.py)

Files in the [cache directory](./meteostat.config.md#properties) which are older than `ttl` seconds are deleted.

## Parameters

| Parameter | Description                                                  | Data Type        | Default Value                                       |
| --------- | ------------------------------------------------------------ | ---------------- | --------------------------------------------------- |
| `ttl`     | Delete files older than this number of seconds               | `int` or `None`  | `None` ([`config.cache_ttl`](./meteostat.config.md#properties)) |

## Returns

`None`

## Example

```python
import meteostat as ms

# Delete cached files older than one day
# highlight-next-line
ms.purge(60 * 60 * 24)
```
