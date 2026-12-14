<!-- PROJECT SHIELDS -->
<div align="center">

[![PyPI Version][pypi-shield]][pypi-url]
[![Issues][issues-shield]][issues-url]
[![MIT License][license-shield]][license-url]

</div>

<!-- PROJECT LOGO -->
<br />
<div align="center">
  <a href="https://github.com/meteostat/meteostat/tree/main/cli">
    <img src="https://media.meteostat.net/icon.svg" alt="Meteostat Logo" width="80" height="80">
  </a>

  <h3 align="center">Meteostat CLI</h3>

  <p align="center">
    Access weather and climate data through the terminal.
    <p>
      <a href="https://meteostat.net/docs/cli"><strong>Explore the docs »</strong></a>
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

![](demo.gif)

## 📚 Installation

```bash
uv tool install meteostat-cli
```

For plotting capabilities (`png` and `svg` output), install the `plot` extra:

```bash
uv tool install "meteostat-cli[plot]"
```

To [contribute to the weather stations directory](https://meteostat.net/docs/cli/stations/contributing) using `meteo station add`, `edit`, `validate` and `build`, install the `contrib` extra:

```bash
uv tool install "meteostat-cli[contrib]"
```

For full provider support, use:

```bash
uv tool install "meteostat-cli[providers]"
```

Alternatively, you can use `uvx`:

```bash
uvx meteostat-cli [YOUR_COMMAND]
```

### ⚡ Shell Completion

```bash
meteo --install-completion   # Bash, Zsh, Fish, PowerShell
```

## 🚀 Usage

Want to know the hottest temperature of 2024 at Frankfurt Airport (station `10637`)? Run the following command:

```bash
meteo daily 10637 -s 2024-01-01 -e 2024-12-31 -p tmax --agg max
```

This will yield the following output:

```
         tmax
station
10637    35.9
```

## 📖 Documentation

Please refer to the [official documentation](https://meteostat.net/docs/cli) for detailed usage instructions and examples.

## 🤝 Contributing

Please read our [contributing guidelines](https://github.com/meteostat/meteostat/blob/main/CONTRIBUTING.md) for details on how to contribute to Meteostat. The CLI lives in the `cli/` folder of the [Meteostat monorepo](https://github.com/meteostat/meteostat).

### Local Development

From inside the `cli/` folder, run:

```bash
uv tool install --force -e ".[plot,contrib,providers]"
```

You can now run the CLI locally using:

```bash
meteo [YOUR_COMMAND]
```

## 📄 License

The Meteostat CLI is licensed under the [**MIT License**](https://github.com/meteostat/meteostat/blob/main/cli/LICENSE). Data provided by Meteostat is licensed under [**Creative Commons Attribution 4.0 International (CC BY 4.0)**](https://creativecommons.org/licenses/by/4.0). See the [documentation](https://meteostat.net/docs/license) for details.

<!-- MARKDOWN LINKS & IMAGES -->

[pypi-shield]: https://img.shields.io/pypi/v/meteostat-cli
[pypi-url]: https://pypi.org/project/meteostat-cli/
[issues-shield]: https://img.shields.io/github/issues/meteostat/meteostat.svg
[issues-url]: https://github.com/meteostat/meteostat/issues
[license-shield]: https://img.shields.io/github/license/meteostat/meteostat.svg
[license-url]: https://github.com/meteostat/meteostat/blob/main/cli/LICENSE
