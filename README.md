<p align="center">
  <a href="https://meteostat.net">
    <img src=".github/assets/banner.svg" alt="Meteostat: the weather's record keeper" width="100%">
  </a>
</p>

<p align="center">
  <a href="https://pypi.org/project/meteostat/"><img src="https://img.shields.io/pypi/v/meteostat?style=flat-square&color=0678be&label=PyPI" alt="PyPI"></a>
  <a href="https://pypi.org/project/meteostat/"><img src="https://img.shields.io/pypi/dm/meteostat?style=flat-square&color=0678be&label=downloads" alt="Downloads"></a>
  <a href="https://codecov.io/gh/meteostat/meteostat"><img src="https://img.shields.io/codecov/c/github/meteostat/meteostat?style=flat-square&label=coverage" alt="Coverage"></a>
  <a href="https://github.com/meteostat/meteostat/actions/workflows/python-provider-tests.yml"><img src="https://img.shields.io/github/actions/workflow/status/meteostat/meteostat/python-provider-tests.yml?style=flat-square&label=provider%20tests" alt="Provider tests"></a>
  <a href="https://github.com/meteostat/meteostat/stargazers"><img src="https://img.shields.io/github/stars/meteostat/meteostat?style=flat-square&color=0678be" alt="Stars"></a>
  <a href="LICENSE"><img src="https://img.shields.io/github/license/meteostat/meteostat?style=flat-square&color=0678be" alt="MIT License"></a>
</p>

<p align="center">
  <b>
    <a href="https://meteostat.net">Website</a> &nbsp;·&nbsp;
    <a href="https://meteostat.net/docs">Documentation</a> &nbsp;·&nbsp;
    <a href="python">Python</a> &nbsp;·&nbsp;
    <a href="cli">CLI</a> &nbsp;·&nbsp;
    <a href="https://meteostat.net/docs/api">JSON API</a> &nbsp;·&nbsp;
    <a href="https://meteostat.net/sponsor">Sponsor</a>
  </b>
</p>

<br>

Meteostat collects weather observations from national weather services and thousands of stations around the world, and turns them into clean, consistent and free data: hourly, daily and monthly time series and climate normals, for any weather station or any place on Earth.

## ⚡ Quick Start

**🐍 Python**: daily weather for any place, interpolated from nearby stations

```sh
pip install meteostat
```

```python
from datetime import date
import meteostat as ms

point = ms.Point(50.1155, 8.6842, 113)  # Frankfurt, Germany
stations = ms.nearby(point, limit=4)
ts = ms.daily(stations, date(2018, 1, 1), date(2018, 12, 31))
df = ms.interpolate(ts, point).fetch()
```

**⌨️ Command line**: the hottest day of 2024 at Frankfurt Airport

```sh
uv tool install meteostat-cli
meteo daily 10637 -s 2024-01-01 -e 2024-12-31 -p tmax --agg max
```

## 🧩 Components

The Python package, JSON API, CLI, webapp and documentation live in this repository; the weather stations directory has its own.

<p align="center">
  <a href="python"><img src=".github/assets/components/python.svg" alt="Python Package" width="33%" align="top"></a><a href="https://rapidapi.com/meteostat/api/meteostat"><img src=".github/assets/components/api.svg" alt="JSON API" width="33%" align="top"></a><a href="cli"><img src=".github/assets/components/cli.svg" alt="CLI" width="33%" align="top"></a><a href="webapp"><img src=".github/assets/components/webapp.svg" alt="Webapp" width="33%" align="top"></a><a href="webapp/docs"><img src=".github/assets/components/docs.svg" alt="Documentation" width="33%" align="top"></a><a href="https://github.com/meteostat/weather-stations"><img src=".github/assets/components/weather-stations.svg" alt="Weather Stations" width="33%" align="top"></a>
</p>

## 📈 By the Numbers

<p align="center">
  <img src=".github/assets/reach.svg" alt="270K+ Python downloads per month, 80K+ website visitors per month, 670+ stars on GitHub, 14K+ API users, 60M+ API and data requests per month" width="100%">
</p>

## 🎓 Used in Research

Meteostat data appears in peer-reviewed studies by researchers at:

<!-- research:start -->
<p align="center"><b>
  <a href="https://doi.org/10.1073/pnas.2507311122">University of Oxford</a> &nbsp;·&nbsp;
  <a href="https://doi.org/10.1038/s41598-023-38392-3">Harvard University</a> &nbsp;·&nbsp;
  <a href="https://doi.org/10.1038/s41598-023-34940-z">MIT</a> &nbsp;·&nbsp;
  <a href="https://doi.org/10.1038/s41598-023-33921-6">ETH Zürich</a> &nbsp;·&nbsp;
  <a href="https://doi.org/10.1021/acsestair.6c00140">NASA JPL</a> &nbsp;·&nbsp;
  <a href="https://doi.org/10.1038/s41598-023-38392-3">Microsoft Research</a>
</b></p>
<!-- research:end -->

<p align="center"><sub>Using Meteostat in your research? Please cite it, see <a href="CITATION.cff">CITATION.cff</a> or <i>Cite this repository</i> in the sidebar.</sub></p>

## 💖 Sponsors

Meteostat is free and open thanks to its sponsors. Your sponsorship pays for servers, data processing and development.

<!-- sponsors:start -->
<p align="center"><sub><b>🥇 GOLD SPONSORS</b></sub></p>
<h3 align="center">
  <a href="https://www.wozalabs.com">Woza Labs</a>
</h3>
<p align="center">
  <a href="https://github.com/sponsors/meteostat"><img src="https://img.shields.io/badge/Sponsor_on_GitHub-ea4aaa?style=for-the-badge&logo=githubsponsors&logoColor=white" alt="Sponsor on GitHub"></a>
  <a href="https://www.patreon.com/meteostat"><img src="https://img.shields.io/badge/Join_on_Patreon-f96854?style=for-the-badge&logo=patreon&logoColor=white" alt="Join on Patreon"></a>
</p>
<p align="center"><sub><a href="https://meteostat.net/sponsor">Tiers and perks »</a></sub></p>
<!-- sponsors:end -->

## 🤝 Contributing

Contributions are welcome, from bug reports to new weather data providers. Please read our [contributing guidelines](CONTRIBUTING.md) first.

<a href="https://github.com/meteostat/meteostat/graphs/contributors">
  <img src="https://contrib.rocks/image?repo=meteostat/meteostat&max=48" alt="Contributors">
</a>

## 📄 License

The code is licensed under the [MIT License](LICENSE). Data provided by Meteostat is generally licensed under [Creative Commons Attribution 4.0 International (CC BY 4.0)](https://creativecommons.org/licenses/by/4.0); see the [documentation](https://meteostat.net/docs/license) for details.

<br>

<p align="center">
  <a href="https://meteostat.net"><img src="https://media.meteostat.net/icon.svg" alt="Meteostat" width="40" height="40"></a>
</p>
