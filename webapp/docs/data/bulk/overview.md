---
title: Bulk Data | Datasets
sidebar_label: Overview
id: data-bulk-overview
slug: /data/bulk
sidebar_position: 1
---

# Bulk Data

The Meteostat bulk data interface provides access to weather and climate data across **all** weather stations in **Parquet** format. It's especially useful for large-scale, spatial analysis. Users are **not required to sign up** for this service.

## 🔌 Access {#access}

This interface does not require an API key. However, when using this service you must comply with our [terms of service](/terms). Please make sure to cache data if possible and forbear from sending malicious calls to this service.

Data is available in three different granularities:

- [Hourly data](/data/bulk/hourly)
- [Daily data](/data/bulk/daily)
- [Monthly data](/data/bulk/monthly)

The latest [real-time observations](/data/bulk/observations) of all weather stations are available as a separate Parquet file.

:::warning
Years without data will return an HTTP `404` status code.
:::

## 🚀 Quick Start {#quick-start}

The download of annual data dumps is dead simple and doesn’t even require an API key:

```bash
curl "https://data.meteostat.net/hourly/2024.parquet" --output "2024.parquet"
```

## 🔄 Update Cycle {#update-cycle}

The dumps are updated regularly, depending on the granularity of records. Recent hourly data should be available after a maximum of 24 hours.

## 📚 Specification {#specification}

This dataset **is not versioned**. Therefore, clients **must be able to handle changes in the data structure**.

- New columns may be added to the datasets **without prior notice**.
- The order of columns may change **without prior notice**.
- Changes to the data types of columns are **not communicated ahead of time** if types can be cast automatically (e.g., integer to float).
- Existing columns may be removed or renamed with a **minimum 90-day notice**.
- Breaking changes will be announced ahead of time in the [changelog](#changelog).

## 📝 Changelog {#changelog}

::changelog{id="bulk"}

## 👀 Learn More {#learn-more}

::doc-cards
