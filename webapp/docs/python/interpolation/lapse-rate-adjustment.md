---
title: Lapse Rate Adjustment | Interpolation | Python Library
sidebar_label: Lapse Rate Adjustment
sidebar_position: 3
---

# Lapse Rate Adjustment

How temperatures are adjusted for the elevation difference between the stations and the point.

Temperature decreases with elevation. Before the weighting, the temperatures (`temp`, `tmin`, `tmax` and the dew point `dwpt`) of every station are adjusted to the elevation of the point using a constant lapse rate ([`lapse_rate`](../api/meteostat.interpolate.md#parameters)). The default is 6.5 °C per 1000 meters, the temperature gradient of the standard atmosphere[^icao]. Near the surface, lapse rates vary with the region, the season and the time of day. In the Alps, for example, yearly lapse rates are about 5.4–5.8 °C per 1000 meters, steeper in summer than in winter[^rolland]. Yet a constant lapse rate is a robust choice for interpolation[^dodson]. In our [benchmarks](./benchmarks.md#lapse-rates), it was more accurate than lapse rates estimated from the stations' data.

The adjustment is applied whenever the point has an elevation. Set `lapse_rate=None` to turn it off.

[^icao]: International Civil Aviation Organization (1993). _Manual of the ICAO Standard Atmosphere_ (Doc 7488/3, 3rd ed.). Montreal: ICAO.

[^rolland]: Rolland, C. (2003). Spatial and seasonal variations of air temperature lapse rates in Alpine regions. _Journal of Climate_, 16(7), 1032–1046. [doi:10.1175/1520-0442(2003)016<1032:SASVOA>2.0.CO;2](<https://doi.org/10.1175/1520-0442(2003)016%3C1032:SASVOA%3E2.0.CO;2>)

[^dodson]: Dodson, R., & Marks, D. (1997). Daily air temperature interpolated at high spatial resolution over a large mountainous region. _Climate Research_, 8(1), 1–20. [doi:10.3354/cr008001](https://doi.org/10.3354/cr008001)

## 🔍 API {#api}

[`meteostat.interpolate`](../api/meteostat.interpolate.md)
