---
title: Documentation
sidebar_label: Overview
sidebar_position: 1
slug: /
---

# Documentation

Meteostat collects weather and climate data from national weather services around the world and publishes it as open data. Use it for research, teaching and commercial projects alike.

## Choose your Interface

All interfaces are built on the same open datasets. Pick the one that fits your workflow.

::interface-cards

[**Meteostat Python**](/python) is at the core: the [**API**](/api) and the [**CLI**](/cli) are built on top of it, and it reads the [**Datasets**](/data), which you can also download directly.

```mermaid
flowchart LR
    API["<b>JSON API</b>"] --> Python(["<b>Python Library</b>"])
    CLI["<b>Command Line</b>"] --> Python
    Python --> Datasets[("<b>Datasets</b>")]

    click Python "/python" "Meteostat Python docs"
    click Datasets "/data" "Meteostat Datasets docs"
    click API "/api" "Meteostat API docs"
    click CLI "/cli" "Meteostat CLI docs"
```

## What Makes Meteostat Different

- **One format for many sources.** Providers such as NOAA, DWD and Environment Canada each publish data in their own format. Meteostat merges and normalizes it, so you don't have to maintain ingestion and quality-control pipelines. See [Data Providers](/providers).
- **Observations, not models.** The data is measured on site by [weather stations](/weather-stations). You can request raw station data without interpolation, or query any geographic point.
- **Long-term records.** Hourly, daily and monthly time series go back decades, which makes them well suited for climate analysis.
- **Open data.** The data is published under CC BY 4.0: free to use, even commercially, as long as you credit Meteostat and its data providers. See [License](/license).

## Good to Know

- [Meteorological Parameters](/parameters): what each column means
- [Formats & Units](/formats): how values are encoded
- [Data Quality](/quality): how data is checked and aggregated
- [FAQ](/faq): common questions
