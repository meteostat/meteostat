# Changelog

## [2.8.0](https://github.com/meteostat/meteostat/compare/v2.7.2...v2.8.0) (2027-01-02)


### Features

* **python:** accept climate normals with 80 % of the years ([#475](https://github.com/meteostat/meteostat/issues/475)) ([d426726](https://github.com/meteostat/meteostat/commit/d426726599a55648278fdb507939d99d40ae457f))
* **python:** prefer observations over model data in climate normals ([#477](https://github.com/meteostat/meteostat/issues/477)) ([e527c53](https://github.com/meteostat/meteostat/commit/e527c5366fb478f6b7959b80c924af71b9762b98))

## [2.7.2](https://github.com/meteostat/meteostat/compare/v2.7.1...v2.7.2) (2027-01-02)


### Bug Fixes

* **python:** drop hourly precipitation of GHCNh BUFR reports ([#456](https://github.com/meteostat/meteostat/issues/456)) ([b7321cd](https://github.com/meteostat/meteostat/commit/b7321cd9e8459180f57e01e9127ec50dcf7b2d2c))
* **python:** drop temperatures beyond the world records ([#457](https://github.com/meteostat/meteostat/issues/457)) ([94e35c0](https://github.com/meteostat/meteostat/commit/94e35c01d9625e1d7f3fbe09111dca89793bc12a))


### Performance Improvements

* **python:** reuse connections when downloading data ([#463](https://github.com/meteostat/meteostat/issues/463)) ([441b78e](https://github.com/meteostat/meteostat/commit/441b78ec22db0dcde242e9f40eaaeb8f1887b158))

## [2.7.1](https://github.com/meteostat/meteostat/compare/v2.7.0...v2.7.1) (2027-01-01)


### Bug Fixes

* **python:** don't calculate dew points from invalid values ([#452](https://github.com/meteostat/meteostat/issues/452)) ([eb782d0](https://github.com/meteostat/meteostat/commit/eb782d0aa7ba9ac8e5472f0c8f821219c3904542))

## [2.7.0](https://github.com/meteostat/meteostat/compare/v2.6.0...v2.7.0) (2027-01-01)


### Features

* **python:** provide the dew point with hourly data ([#449](https://github.com/meteostat/meteostat/issues/449)) ([d2b078b](https://github.com/meteostat/meteostat/commit/d2b078b4b752baa46df52f1f773bd563ffa7a5a3))

## [2.6.0](https://github.com/meteostat/meteostat/compare/v2.5.0...v2.6.0) (2026-12-31)


### Features

* **python:** add annual time series ([#434](https://github.com/meteostat/meteostat/issues/434)) ([e111590](https://github.com/meteostat/meteostat/commit/e111590bfd5f839d871ca92055145be38ee10850))
* **python:** add functions for climate analysis ([#443](https://github.com/meteostat/meteostat/issues/443)) ([b884de2](https://github.com/meteostat/meteostat/commit/b884de279c5b0a934a969c17fbff0f51a574b2ef))
* **python:** add nearest() and dew_point() ([#442](https://github.com/meteostat/meteostat/issues/442)) ([5292e31](https://github.com/meteostat/meteostat/commit/5292e314b83d4b8975570bcc85eb7639afbd453e))
* **python:** interpolate snow depth conditionally ([#427](https://github.com/meteostat/meteostat/issues/427)) ([720f559](https://github.com/meteostat/meteostat/commit/720f559d354504ff789ac014ea82c1ffb1367aba))


### Bug Fixes

* **python:** drop GHCNh values that failed NOAA quality checks ([#432](https://github.com/meteostat/meteostat/issues/432)) ([80e17cb](https://github.com/meteostat/meteostat/commit/80e17cbb3613f4674b74a45767b96033bf90ffa3))
* **python:** interpolate series with a time zone in UTC ([#431](https://github.com/meteostat/meteostat/issues/431)) ([d1ca70c](https://github.com/meteostat/meteostat/commit/d1ca70c2991631b7841b4672818264dca4112ded))


### Performance Improvements

* **python:** speed up the validation of values ([#445](https://github.com/meteostat/meteostat/issues/445)) ([9af606c](https://github.com/meteostat/meteostat/commit/9af606ceefaac4aae3d604273500d289bfac557f))

## [2.5.0](https://github.com/meteostat/meteostat/compare/v2.4.2...v2.5.0) (2026-12-30)


### Features

* **python:** interpolate with angular distance weighting ([#421](https://github.com/meteostat/meteostat/issues/421)) ([1a98e4b](https://github.com/meteostat/meteostat/commit/1a98e4ba029d71bac743ff48eb7b40bc3b0b5143))


### Bug Fixes

* count absent years toward max_missing in normals ([#419](https://github.com/meteostat/meteostat/issues/419)) ([1cd0919](https://github.com/meteostat/meteostat/commit/1cd0919519a59ac2188c62d839ab78a97d68b23b))
* **python:** apply start or end if only one of them is given ([#417](https://github.com/meteostat/meteostat/issues/417)) ([02dc438](https://github.com/meteostat/meteostat/commit/02dc4381e9efe6e343fe244ac1981508fc186e27))
* **python:** check the age of DWD MOSMIX forecasts in UTC ([#413](https://github.com/meteostat/meteostat/issues/413)) ([cd7e6b8](https://github.com/meteostat/meteostat/commit/cd7e6b8a50fcec67438d1be204f384425e306bed))
* **python:** read weather intensity and all cloud layers from METAR reports ([#420](https://github.com/meteostat/meteostat/issues/420)) ([eb29b58](https://github.com/meteostat/meteostat/commit/eb29b58df8ffb1de1d1dcc9dd970438393961480))

## [2.4.2](https://github.com/meteostat/meteostat/compare/v2.4.1...v2.4.2) (2026-12-27)


### Bug Fixes

* **python:** count each timestamp once in completeness() ([#404](https://github.com/meteostat/meteostat/issues/404)) ([12e25db](https://github.com/meteostat/meteostat/commit/12e25db87760420beac699262e68ffe6a486cded))
* **python:** don't fail validate() on missing values ([#408](https://github.com/meteostat/meteostat/issues/408)) ([3a97225](https://github.com/meteostat/meteostat/commit/3a9722542e9c2da230382b240c89ffcbf31c7dff))
* **python:** don't return DWD hourly data of another station ([#410](https://github.com/meteostat/meteostat/issues/410)) ([c278660](https://github.com/meteostat/meteostat/commit/c2786603843047d7a923078c6f2c21cf1a48fd2d))
* **python:** keep data when filling from a start between two rows ([#409](https://github.com/meteostat/meteostat/issues/409)) ([3c7c114](https://github.com/meteostat/meteostat/commit/3c7c1145fc791f842c3b2867da88e0aec5e429df))
* **python:** keep DWD POI weather codes if some are missing ([#411](https://github.com/meteostat/meteostat/issues/411)) ([5dfe8a6](https://github.com/meteostat/meteostat/commit/5dfe8a6876c3ac6c371ab64ee89d1fd141b9f47e))
* **python:** log the HTTP status of failed met.no requests ([#407](https://github.com/meteostat/meteostat/issues/407)) ([7145e99](https://github.com/meteostat/meteostat/commit/7145e99cbcf30828494d4ed5845c76241596db5b))
* **python:** reject negative radius and limit in nearby() ([#405](https://github.com/meteostat/meteostat/issues/405)) ([309d3f1](https://github.com/meteostat/meteostat/commit/309d3f1b6125a7a5e596239b1ea1c53a8ca57813))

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
