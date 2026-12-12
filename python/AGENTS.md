## Package

- Meteostat Python library, part of the Meteostat monorepo (see `../AGENTS.md`)
- Run all commands from this folder (`poetry install`, `poetry run pytest`, ...)

## Documentation

- https://github.com/meteostat/docs
- Use Context7 MCP server (library: `dev_meteostat_net`) for documentation beyond the codebase

## Testing

- Use `pytest` for testing
- Test levels:
  - Unit tests: Individual functions and methods (mocked dependencies & data)
  - Integration tests: Interactions between components (mocked data)
  - Provider tests: Chronological data fetching to ensure compatibility with external APIs (real data)
- EVERY provider MUST have a corresponding provider test