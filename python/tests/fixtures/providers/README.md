# Provider fixtures

Data the unit tests in `tests/unit/providers` feed to the providers, in the units of each source. The tests check that the providers return Meteostat's units (°C, mm, cm for snow, km/h, °, hPa at sea level, m for visibility, minutes, oktas).

All fixtures are **real data**, trimmed to a few records, except where marked _constructed_. Values were downloaded on 2026-12-07.

| Fixture | Source | Station | Period |
|---|---|---|---|
| `dwd/ftp/.../hourly/*/recent/stundenwerte_*_01420_akt.zip` | DWD Open Data, hourly observations | Frankfurt/Main (01420) | 2026-11-20 09–14 UTC; sun: 2026-11-24; cloud cover: 2026-01-26 (includes `-1`, sky not visible) |
| `dwd/ftp/.../daily/kl/recent/tageswerte_KL_01048_akt.zip` | DWD Open Data, daily KL | Dresden-Klotzsche (01048) | 2026-01-04..10 (snow depth, sunshine) |
| `dwd/ftp/.../monthly/kl/recent/monatswerte_KL_01420_akt.zip` | DWD Open Data, monthly KL | Frankfurt/Main (01420) | 2026-06..08 |
| `dwd/ftp/.../CLIMAT/monthly/qc/*/recent/10637.txt` | DWD CLIMAT | Frankfurt (10637) | 2025 |
| `dwd/poi/10488-BEOB.csv`, `10578-BEOB.csv` | DWD POI (`weather/weather_reports/poi`) | Dresden-Klotzsche, Fichtelberg | 2026-12-06/07 |
| `dwd/poi/10381-BEOB.csv` | DWD POI (`weather/weather_reports/poi`) | Berlin-Dahlem | 2026-12-25/26 (missing weather code at 06 UTC, downloaded 2026-12-26) |
| `dwd/mosmix/MOSMIX_L_LATEST_10637.kmz` | DWD MOSMIX_L | Frankfurt (10637) | issued 2026-12-07 09 UTC, 9 time steps |
| `eccc/*.json` | MSC GeoMet API (api.weather.gc.ca) | Ottawa CDA RCS (6105978), Ottawa Intl (6106001), Toronto Intl A (6158731), Delhi CS (6131983) | hourly 2025-04-03; daily 2025-02-05..10; monthly 2005 |
| `gsa/*.json` | GeoSphere Austria Data Hub | Wien Hohe Warte (5904; SYNOP 11035) | hourly/daily 2026-01-09..11; monthly 2026-01..03; SYNOP 2026-11-02 06–12 UTC |
| `noaa/ghcnd/.../USW00094846.dly` | GHCNd | Chicago O'Hare | January 1984; TAVG January 2005 (no TMAX that month) |
| `noaa/ghcnd/.../USS0009G09S.dly` | GHCNd | SNOTEL site USS0009G09S | AWDR, July 2012 |
| `noaa/ghcnd/.../USW00021504.dly` | GHCNd | Hilo International Airport | TMAX/TMIN March 2021 (TMIN on the 31st has quality flag G, downloaded 2026-12-14) |
| `noaa/ghcnd/.../CONSTRUCTED.dly` | _constructed_ | – | ACMC 0, 25, 50, 75, 100 %: every ACMC value in GHCNd is 0 (checked at all 10 stations that have the element) |
| `noaa/ghcnh/2024/psv/GHCNh_USW00094846_2024.psv` | GHCNh | Chicago O'Hare | 2024-01-07 11 UTC, 2024-01-09 15–16 UTC |
| `noaa/ghcnh/2006/psv/GHCNh_USW00004201_2006.psv` | GHCNh | Scappoose Industrial Airpark | 2006-09-01 12–14 UTC, 2006-09-02 09–12 UTC (temperatures with quality code 6, downloaded 2026-12-31) |
| `noaa/ghcnh/2005/psv/GHCNh_USC00410518_2005.psv` | GHCNh | US cooperative station USC00410518 | 2005-04-22 14–16 UTC (precipitation with quality code R, downloaded 2026-12-31) |
| `noaa/isd_lite/2024/725300-94846-2024.gz` | ISD-Lite | Chicago O'Hare | 2024-01-09 15–17 UTC, 2024-01-01 01 UTC (trace precipitation) |
| `noaa/metar/*.txt` | aviationweather.gov (raw METAR) | KJFK, PANC (US units), EDDF (knots, hPa), UUEE (m/s) | 2026-12-06/07 |
| `era5/constructed_raw.csv` | _constructed_ | – | raw values in ERA5-Land units (K, m, m/s): real data needs a Climate Data Store key |
| `metno/oslo.json` | MET Norway Locationforecast 2.0 (compact) | Oslo | issued 2026-12-07, 6 time steps |
| `meteostat/**/10637.csv.gz` | Meteostat bulk data | Frankfurt/Main (10637) | hourly 2024-01-01, daily 2024-01, monthly 2024 |

The DWD FTP fixtures mirror the server's paths below `dwd/ftp`, so the tests can serve them with a fake FTP connection (`FakeFTP` in `tests/unit/providers/conftest.py`). GHCNd fixtures do the same below `noaa/ghcnd`.

When trimming a file, keep its header (and for DWD zip files, the original file names): the providers locate files and columns by name.
