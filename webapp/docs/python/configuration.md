---
title: Configuration | Python Library
sidebar_label: Configuration
sidebar_position: 9
---

# Configuration

The Meteostat Python library allows you to customize its behavior through a configuration system. You can set various options that affect how data is retrieved, cached, and processed. The configuration can be modified at runtime using the [`meteostat.config`](./api/meteostat.config.md) module.

## 🚀 Example {#example}

```python
import meteostat as ms

# Set the cache directory
ms.config.cache_directory = '/path/to/cache'

# Now all data will be cached in the specified directory
# Your code here
```

## ⏳ Temporary Changes {#override}

[`ms.config.override`](./api/meteostat.config.override.md) changes settings only inside a `with` block. The previous settings apply again when the block exits. The override is local to the current thread or asyncio task.

```python
from datetime import datetime
import meteostat as ms

start = datetime(2024, 1, 1)
end = datetime(2024, 1, 31, 23, 59)

# Skip the cache and model data for this request only
with ms.config.override(cache_enable=False, include_model_data=False):
    df = ms.hourly('10637', start, end).fetch()
```

## 🌍 Environment Variables {#environment-variables}

Every setting can also be set through an environment variable with the `MS_` prefix, e.g. `MS_CACHE_DIRECTORY`. Values other than strings are parsed as JSON (e.g. `MS_BLOCK_LARGE_REQUESTS=false`).

## 🪪 User-Agent {#user-agent}

All HTTP requests identify as `meteostat/<version>`. Set [`user_agent`](./api/meteostat.config.md#properties) to identify your application instead. This also satisfies the MET Norway and Aviation Weather Center providers, which require a unique User-Agent:

```python
import meteostat as ms

ms.config.user_agent = 'my-app/1.0 (contact@example.com)'
```

## 🔍 API {#api}

[`meteostat.config`](./api/meteostat.config.md)
