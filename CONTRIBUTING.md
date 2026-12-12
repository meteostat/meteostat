# Contributing to Meteostat

We welcome contributions! This repository is a monorepo:

- [`python/`](python): the Meteostat Python library. Please read our [contributing guidelines](https://meteostat.net/docs/python/contributing) for detailed information on how to get started.
- [`api/`](api): the Meteostat API. See its [README](api/README.md#development).

Each folder is a separate Poetry project: run `poetry install` inside the folder you're working on.

Please use [Conventional Commits](https://www.conventionalcommits.org). Releases and changelogs are generated from them, separately for each folder.
