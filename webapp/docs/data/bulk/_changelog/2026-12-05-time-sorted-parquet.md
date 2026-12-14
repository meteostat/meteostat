---
title: Time-Sorted Parquet Files
date: 2026-12-05
---

The hourly, daily and monthly Parquet files are now organized by time instead of by weather station. Each file contains one row group per day (hourly and daily data) or per year (monthly data), with rows sorted by station and time within each row group. Readers can now fetch a single period across all weather stations without downloading the whole file, and the files are significantly smaller. Files for past years are converted gradually as they are regenerated.

The columns and data types are unchanged. If your code relies on the previous row order, sort the data explicitly. To access the data of individual weather stations, use the [time series](/data/timeseries) files.
