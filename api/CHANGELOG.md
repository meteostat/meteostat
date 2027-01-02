# Changelog

## [0.5.0](https://github.com/meteostat/meteostat/compare/api-v0.4.1...api-v0.5.0) (2027-01-02)


### Features

* **api:** prefer stations at a similar elevation for point data ([#469](https://github.com/meteostat/meteostat/issues/469)) ([21751cc](https://github.com/meteostat/meteostat/commit/21751cc0169fa0fb9f938091ee8fabfc13149cdb))


### Bug Fixes

* **api:** bump meteostat from 2.7.1 to 2.7.2 ([#474](https://github.com/meteostat/meteostat/issues/474)) ([d47f7bf](https://github.com/meteostat/meteostat/commit/d47f7bf1783c91ef3761af258cf2511736afd22a))


### Performance Improvements

* **api:** cache climate data and older time series for 30 days ([#473](https://github.com/meteostat/meteostat/issues/473)) ([09816c7](https://github.com/meteostat/meteostat/commit/09816c7de6aeab47f4f162b9afc77ba1eff76f4d))

## [0.4.1](https://github.com/meteostat/meteostat/compare/api-v0.4.0...api-v0.4.1) (2027-01-01)


### Bug Fixes

* **api:** use the library's dew points ([#451](https://github.com/meteostat/meteostat/issues/451)) ([8c68f3a](https://github.com/meteostat/meteostat/commit/8c68f3ab42adc3ef03c0c951da48a78346bd0cdc))

## [0.4.0](https://github.com/meteostat/meteostat/compare/api-v0.3.0...api-v0.4.0) (2026-12-31)


### Features

* **api:** add annual data ([#436](https://github.com/meteostat/meteostat/issues/436)) ([4d9d83c](https://github.com/meteostat/meteostat/commit/4d9d83c7c4d61f32d8d20ba6c461165d74a0838b))
* **api:** add trends and anomalies ([#444](https://github.com/meteostat/meteostat/issues/444)) ([19c3407](https://github.com/meteostat/meteostat/commit/19c3407018883fd741f83d9aaaaeb2d32995bdf7))


### Bug Fixes

* **api:** allow 30 days of hourly data when the clocks go back ([#435](https://github.com/meteostat/meteostat/issues/435)) ([63ec4fc](https://github.com/meteostat/meteostat/commit/63ec4fc9a13c0e5cd180d1efc5aefb611d940a9a))
* **api:** bump fastapi in /api in the runtime group ([#430](https://github.com/meteostat/meteostat/issues/430)) ([0177243](https://github.com/meteostat/meteostat/commit/017724355d555e76b935875962d0e3889509f8c7))
* **api:** select stations for normals per parameter and return normals once ([#446](https://github.com/meteostat/meteostat/issues/446)) ([5caae61](https://github.com/meteostat/meteostat/commit/5caae61ee981087edce5fd3b49b7908bb98621c7))

## [0.3.0](https://github.com/meteostat/meteostat/compare/api-v0.2.2...api-v0.3.0) (2026-12-30)


### Features

* add station requirements to provider metadata ([#394](https://github.com/meteostat/meteostat/issues/394)) ([4ead734](https://github.com/meteostat/meteostat/commit/4ead7346e7f8c9099b90fb4a448b1a11abdb877b))
* **python:** interpolate with angular distance weighting ([#421](https://github.com/meteostat/meteostat/issues/421)) ([1a98e4b](https://github.com/meteostat/meteostat/commit/1a98e4ba029d71bac743ff48eb7b40bc3b0b5143))


### Bug Fixes

* **api:** bump meteostat from 2.3.2 to 2.4.1 in /api ([#425](https://github.com/meteostat/meteostat/issues/425)) ([34135df](https://github.com/meteostat/meteostat/commit/34135df92d8bd361245ba49e724701c8b99f6acb))
* **api:** bump meteostat from 2.4.1 to 2.5.0 ([#426](https://github.com/meteostat/meteostat/issues/426)) ([ebdb571](https://github.com/meteostat/meteostat/commit/ebdb571d128f19eb2dd7ad890d42bbf8e5db3e0e))
* **api:** bump the runtime group in /api with 3 updates ([#423](https://github.com/meteostat/meteostat/issues/423)) ([a84aaf0](https://github.com/meteostat/meteostat/commit/a84aaf036e28db648c5fd3d09d7b615f09ceae86))
* **api:** compare hourly ranges in UTC across daylight saving changes ([#393](https://github.com/meteostat/meteostat/issues/393)) ([f9bd698](https://github.com/meteostat/meteostat/commit/f9bd698baa25ed989adc4b2d7c9bb3b76f3a3aaf))
* **api:** leave out periods without any data ([#400](https://github.com/meteostat/meteostat/issues/400)) ([fbf3521](https://github.com/meteostat/meteostat/commit/fbf35210b9b4885fe942c81cdaa22cc9486ce532))

## [0.2.2](https://github.com/meteostat/meteostat/compare/api-v0.2.1...api-v0.2.2) (2026-12-17)


### Bug Fixes

* **api:** reject conflicting station search parameters ([#380](https://github.com/meteostat/meteostat/issues/380)) ([124439f](https://github.com/meteostat/meteostat/commit/124439f33844ad6e72f28032bfa52da01705d761)), closes [#378](https://github.com/meteostat/meteostat/issues/378)


### Performance Improvements

* **api:** return freed memory to the system ([#382](https://github.com/meteostat/meteostat/issues/382)) ([db6a3e3](https://github.com/meteostat/meteostat/commit/db6a3e35507c422a2523bae70ffded44682e1606))

## [0.2.1](https://github.com/meteostat/meteostat/compare/api-v0.2.0...api-v0.2.1) (2026-12-15)


### Performance Improvements

* **api:** check point candidates in batches and reuse their data ([#373](https://github.com/meteostat/meteostat/issues/373)) ([ea0cf26](https://github.com/meteostat/meteostat/commit/ea0cf26632ad279cd3adee2835fbf00c166e6392))

## [0.2.0](https://github.com/meteostat/meteostat/compare/api-v0.1.0...api-v0.2.0) (2026-12-15)


### Features

* **api:** support HEAD requests ([#370](https://github.com/meteostat/meteostat/issues/370)) ([f1a04f2](https://github.com/meteostat/meteostat/commit/f1a04f297bd9ee769427d136426a5cae591b6cd2))

## 0.1.0 (2026-12-13)


### Features

* **api:** add Cache-Control headers ([#352](https://github.com/meteostat/meteostat/issues/352)) ([6359c87](https://github.com/meteostat/meteostat/commit/6359c87a992872f4108ea15ea6b7dc190ea9d00d))
* **api:** add data source interfaces and library-based defaults ([#346](https://github.com/meteostat/meteostat/issues/346)) ([739a1dd](https://github.com/meteostat/meteostat/commit/739a1dd8344d52a31b789073131e9b6495399b9d))
* **api:** add meta information endpoints and tools ([#347](https://github.com/meteostat/meteostat/issues/347)) ([a598497](https://github.com/meteostat/meteostat/commit/a598497d9b1ff967c06dcba133dafd331989497e))
* **api:** add point data ([#351](https://github.com/meteostat/meteostat/issues/351)) ([ffecf9a](https://github.com/meteostat/meteostat/commit/ffecf9af62f43c91919d55d222c091c4656c42f7))
* **api:** add station time series and climate normals ([#349](https://github.com/meteostat/meteostat/issues/349)) ([1426803](https://github.com/meteostat/meteostat/commit/1426803e2dd9e25828c61f3229cac59650fd31f9))
* **api:** add weather station endpoints and tools ([#348](https://github.com/meteostat/meteostat/issues/348)) ([9553389](https://github.com/meteostat/meteostat/commit/95533893565bf5fca2c2001f47df80ee689ef038))
* **api:** lay the groundwork for the HTTP API and MCP server ([#345](https://github.com/meteostat/meteostat/issues/345)) ([bc70ef2](https://github.com/meteostat/meteostat/commit/bc70ef280b09a00e65f1806b32a129016b2694f1))
* **api:** prepare the Meteostat API 0.1.0 release ([#353](https://github.com/meteostat/meteostat/issues/353)) ([e664b49](https://github.com/meteostat/meteostat/commit/e664b49efef03c1ccd1039b2fc2784c68e226d37))
