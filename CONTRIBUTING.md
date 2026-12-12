# Contributing to Meteostat

We welcome contributions! This repository is a monorepo:

- [`python/`](python): the Meteostat Python library. Please read our [contributing guidelines](https://meteostat.net/docs/python/contributing) for detailed information on how to get started.
- [`api/`](api): the Meteostat API. See its [README](api/README.md#development).

Each folder is a separate Poetry project: run `poetry install` inside the folder you're working on.

Please use [Conventional Commits](https://www.conventionalcommits.org). Releases and changelogs are generated from them, separately for each folder.

## 🚀 Releases

Each package is released on its own. [release-please](https://github.com/googleapis/release-please) reads the [Conventional Commits](https://www.conventionalcommits.org) that touch a package's folder and opens a release PR for it. Merging the release PR creates the package's tag and GitHub release and publishes it.

Configuration: [`release-please-config.json`](release-please-config.json), [`.release-please-manifest.json`](.release-please-manifest.json) and [`.github/workflows/release.yml`](.github/workflows/release.yml).
