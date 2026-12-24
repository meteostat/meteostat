# Changelog

## [2.4.1](https://github.com/meteostat/meteostat/compare/v2.4.0...v2.4.1) (2026-12-24)


### Bug Fixes

* **python:** cache ERA5 chunks which aren't stored ([#402](https://github.com/meteostat/meteostat/issues/402)) ([d82849c](https://github.com/meteostat/meteostat/commit/d82849c37025be2ce8c0858aaa7f6b41d9f68ac3))
* **python:** clamp cloud cover conversion to the 0-8 okta scale ([#397](https://github.com/meteostat/meteostat/issues/397)) ([5136841](https://github.com/meteostat/meteostat/commit/513684121bbf975bf94b20b442852893d33a1823))
* **python:** reject boolean values for non-boolean config settings ([#399](https://github.com/meteostat/meteostat/issues/399)) ([8779c6b](https://github.com/meteostat/meteostat/commit/8779c6b46180dad87d6925e0f77474e4fccae5e3))
* **python:** reject non-finite Point coordinates ([#398](https://github.com/meteostat/meteostat/issues/398)) ([1f8c8e0](https://github.com/meteostat/meteostat/commit/1f8c8e0a447a1ff313ad46f1e996cd3a0e334564))
* **python:** skip GHCND elements without usable values ([#401](https://github.com/meteostat/meteostat/issues/401)) ([30ce103](https://github.com/meteostat/meteostat/commit/30ce10381354969e98fa1faf766ab1e84a332a55))

## [2.4.0](https://github.com/meteostat/meteostat/compare/v2.3.4...v2.4.0) (2026-12-22)


### Features

* add station requirements to provider metadata ([#394](https://github.com/meteostat/meteostat/issues/394)) ([4ead734](https://github.com/meteostat/meteostat/commit/4ead7346e7f8c9099b90fb4a448b1a11abdb877b))

## [2.3.4](https://github.com/meteostat/meteostat/compare/v2.3.3...v2.3.4) (2026-12-21)


### Bug Fixes

* **python:** count calendar months in monthly completeness ([#392](https://github.com/meteostat/meteostat/issues/392)) ([61d447b](https://github.com/meteostat/meteostat/commit/61d447b2b2041756c1f91dc39c46f1610b9169e8))
* **python:** return a direction for fractional wind degrees in to_direction ([#390](https://github.com/meteostat/meteostat/issues/390)) ([7fca03c](https://github.com/meteostat/meteostat/commit/7fca03cc01adc73dd4f708529ac340a664d03f1f))

## [2.3.3](https://github.com/meteostat/meteostat/compare/v2.3.2...v2.3.3) (2026-12-18)


### Bug Fixes

* **python:** prefer the last time series in merge() again ([#386](https://github.com/meteostat/meteostat/issues/386)) ([c177c95](https://github.com/meteostat/meteostat/commit/c177c95db6cc4d97da2dbdadb062e998a0698db9))

## [2.3.2](https://github.com/meteostat/meteostat/compare/v2.3.1...v2.3.2) (2026-12-15)


### Performance Improvements

* **python:** speed up interpolation, normals and repeated data loading ([#372](https://github.com/meteostat/meteostat/issues/372)) ([22ec106](https://github.com/meteostat/meteostat/commit/22ec106eca7102fdd81333074bd59cd0d243320f))

## [2.3.1](https://github.com/meteostat/meteostat/compare/v2.3.0...v2.3.1) (2026-12-14)


### Bug Fixes

* **python:** drop GHCNd values that failed NOAA quality checks ([#362](https://github.com/meteostat/meteostat/issues/362)) ([4006b03](https://github.com/meteostat/meteostat/commit/4006b03cffad01f6807bebe8525e3717ff9b4599)), closes [#357](https://github.com/meteostat/meteostat/issues/357)
* **python:** match CLIMAT files by station prefix only ([#360](https://github.com/meteostat/meteostat/issues/360)) ([007cf83](https://github.com/meteostat/meteostat/commit/007cf8330dabe68528eac3c5f953df22cf00ba6f))
