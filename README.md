<!-- PROJECT SHIELDS -->
<div align="center">
  
  [![Downloads][downloads-shield]][downloads-url]
  [![Coverage][coverage-shield]][coverage-url]
  [![Provider Tests][provider-tests-shield]][provider-tests-url]
  [![Issues][issues-shield]][issues-url]
  [![MIT License][license-shield]][license-url]
  [![Stargazers][stars-shield]][stars-url]
  
</div>


<!-- PROJECT LOGO -->
<br />
<div align="center">
  <a href="https://github.com/meteostat/meteostat">
    <img src="https://media.meteostat.net/icon.svg" alt="Meteostat Logo" width="80" height="80">
  </a>

  <h3 align="center">Meteostat</h3>

  <p align="center">
    Access and analyze historical weather and climate data.
    <p>
      <a href="https://meteostat.net/docs"><strong>Explore the docs »</strong></a>
    </p>
    <p>
      <a href="https://meteostat.net">Visit Website</a>
      &middot;
      <a href="https://github.com/meteostat/meteostat/issues">Report Bug</a>
      &middot;
      <a href="https://github.com/orgs/meteostat/discussions">Request Feature</a>
    </p>
  </p>
</div>

## 📦 Packages

This repository contains Meteostat's open source software:

| Folder              | Package                                    | Published as                                         | Tags            |
| ------------------- | ------------------------------------------ | ---------------------------------------------------- | --------------- |
| [`python`](python)  | Meteostat Python library                   | [`meteostat`](https://pypi.org/project/meteostat/) on PyPI | `v<version>`    |
| [`api`](api)        | Meteostat API (RESTful JSON API, concept)  | `ghcr.io/meteostat/api` Docker image                 | `api-v<version>` |

## 🐍 Python Library

```sh
pip install meteostat
```

```python
from datetime import date
import meteostat as ms

POINT = ms.Point(50.1155, 8.6842, 113)
stations = ms.nearby(POINT, limit=4)
ts = ms.daily(stations, date(2018, 1, 1), date(2018, 12, 31))
df = ms.interpolate(ts, POINT).fetch()
```

See the [library README](python/README.md) and the [documentation](https://meteostat.net/docs/python) for more.

## 🚀 Releases

Each package is released on its own. [release-please](https://github.com/googleapis/release-please) reads the [Conventional Commits](https://www.conventionalcommits.org) that touch a package's folder and opens a release PR for it. Merging the release PR creates the package's tag and GitHub release and publishes it.

Configuration: [`release-please-config.json`](release-please-config.json), [`.release-please-manifest.json`](.release-please-manifest.json) and [`.github/workflows/release.yml`](.github/workflows/release.yml).

## 🤝 Contributing

Please read our [contributing guidelines](CONTRIBUTING.md).

## 📄 License

Meteostat is licensed under the [**MIT License**](LICENSE). Data provided by Meteostat is generally licensed under the [**Creative Commons Attribution 4.0 International (CC BY 4.0)**](https://creativecommons.org/licenses/by/4.0) license. Please refer to the [documentation](https://meteostat.net/docs/license) for more information.


<!-- MARKDOWN LINKS & IMAGES -->
[downloads-shield]: https://img.shields.io/pypi/dm/meteostat
[downloads-url]: https://pypi.org/project/meteostat/
[coverage-shield]: https://codecov.io/gh/meteostat/meteostat/branch/main/graph/badge.svg
[coverage-url]: https://codecov.io/gh/meteostat/meteostat
[provider-tests-shield]: https://github.com/meteostat/meteostat/actions/workflows/python-provider-tests.yml/badge.svg
[provider-tests-url]: https://github.com/meteostat/meteostat/actions/workflows/python-provider-tests.yml
[issues-shield]: https://img.shields.io/github/issues/meteostat/meteostat.svg
[issues-url]: https://github.com/meteostat/meteostat/issues
[license-shield]: https://img.shields.io/github/license/meteostat/meteostat.svg
[license-url]: https://github.com/meteostat/meteostat?tab=readme-ov-file#-license
[stars-shield]: https://img.shields.io/github/stars/meteostat/meteostat.svg
[stars-url]: https://github.com/meteostat/meteostat/stargazers
