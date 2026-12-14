## Repository

- https://github.com/meteostat/meteostat
- Monorepo:
  - `python/`: Meteostat Python library (see `python/AGENTS.md`), released as `v<version>` to PyPI
  - `api/`: Meteostat API (FastAPI), released as `api-v<version>` to `meteostat/api` (Docker Hub) and `ghcr.io/meteostat/api`
  - `cli/`: Meteostat CLI (`meteo` command, Typer), released as `cli-v<version>` to PyPI (`meteostat-cli`)
  - `webapp/`: Meteostat webapp and documentation (Vue, Vite, Cloudflare Worker; docs in `webapp/docs/`), an npm project deployed to meteostat.net on every push to `main` that touches `webapp/`
- `python/` and `api/` are separate Poetry projects, `cli/` is a uv project, `webapp/` is an npm project; run commands from inside the folder
- Use `gh` CLI to access issues, workflows, and more
- Use Conventional Commits (ONLY `chore`, `ci`, `docs`, `feat`, `fix`, `perf`, `refactor`, `style`, `test` types allowed)
  - Keep each commit within one package where possible: release-please builds each package's version and changelog from the commits that touch its folder
- Naming: always "Meteostat API" (env prefix `MS_API_`), never "Meteostat Server"
