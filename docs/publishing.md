# Publishing

Before publishing, make sure CI is green.

## Fortran MCP Releases

1. Bump the version in `pyproject.toml` and `CHANGELOG.md`, then run `uv lock` to
   update the project entry in `uv.lock`. CI installs with `uv sync --locked` and
   fails if the lockfile is stale.
2. Commit, push to `main`, and wait for CI.
3. Create and push a matching `v<version>` tag to trigger the
   `Publish PyPI package` workflow (`.github/workflows/publish-pypi.yml`),
   which builds and publishes the distributions.

## Data Bundle Releases

Trigger the `Publish Data` workflow (`.github/workflows/publish-data.yml`) with a
`data_version` in `YYYY.MM.N` format. It rebuilds the corpus from
`docs/sources.toml` and publishes the catalog and both bundles as a GitHub
Release. Data releases are independent of PyPI releases.

See [Data bundle format](bundles.md) for the artifact contract.
