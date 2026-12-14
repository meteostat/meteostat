---
title: meteostat.config.override | API Reference | Python Library
sidebar_label: ms.config.override
sidebar_position: 25
---

# meteostat.config.override

Change configuration settings temporarily.

- **Type:** _Method_ of [`meteostat.config`](./meteostat.config.md)
- **Source Code:** [GitHub](https://github.com/meteostat/meteostat/blob/main/python/meteostat/api/config.py#L128)

`override` is a context manager: the settings apply to everything inside the `with` block, and the previous settings
apply again when the block exits, also on errors. Do everything that needs the settings inside the block, including
`fetch()`.

- The override is local to the current thread or asyncio task, so concurrent overrides don't affect each other. New
  threads don't see it.
- Inside the block, assigning an overridden setting (e.g. `ms.config.cache_enable = True`) raises an `AttributeError`.
- Endpoints which providers read once at import (`hourly_endpoint`, `daily_endpoint`, `monthly_endpoint`,
  `aviationweather_endpoint` and `dwd_ftp_host`) aren't affected. Set them through environment variables instead.

## Parameters

| Parameter    | Description                                                         | Type  |
| ------------ | ------------------------------------------------------------------- | ----- |
| `**settings` | The [settings](./meteostat.config.md#properties) to change, by name | `Any` |

An unknown setting raises a `KeyError`.

## Returns

A context manager.

## Example

```python
from datetime import datetime
import meteostat as ms

start = datetime(2024, 1, 1)
end = datetime(2024, 1, 31, 23, 59)

# Fetch fresh data without model data, just for this request
# highlight-next-line
with ms.config.override(cache_enable=False, include_model_data=False):
    df = ms.hourly('10637', start, end).fetch()
```
