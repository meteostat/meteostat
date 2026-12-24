# Changelog

## [0.3.0](https://github.com/meteostat/meteostat/compare/api-v0.2.2...api-v0.3.0) (2026-12-24)


### Features

* add station requirements to provider metadata ([#394](https://github.com/meteostat/meteostat/issues/394)) ([4ead734](https://github.com/meteostat/meteostat/commit/4ead7346e7f8c9099b90fb4a448b1a11abdb877b))


### Bug Fixes

* **api:** compare hourly ranges in UTC across daylight saving changes ([#393](https://github.com/meteostat/meteostat/issues/393)) ([f9bd698](https://github.com/meteostat/meteostat/commit/f9bd698baa25ed989adc4b2d7c9bb3b76f3a3aaf))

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
