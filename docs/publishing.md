# Publishing

Before publishing, make sure CI is green.

## Fortran MCP Releases

1. Bump the version in `pyproject.toml` and `CHANGELOG.md`, then run `uv lock` to
   update the project entry in `uv.lock`. CI installs with `uv sync --locked` and
   fails if the lockfile is stale.
2. Commit, push to `main`, and wait for CI.
3. Create and push a matching `v<version>` tag to trigger the
   `Publish PyPI package` workflow (`.github/workflows/publish-pypi.yml`),
   which builds and publishes the distributions. If you also create a GitHub
   Release for the tag, pass `--latest=false`; older server versions still
   resolve the data catalog through GitHub's latest-release pointer.

## Data Bundle Releases

Trigger the `Publish Data` workflow (`.github/workflows/publish-data.yml`) with a
`data_version` in `YYYY.MM.N` format. It rebuilds the corpus from
`docs/sources.toml`, publishes the catalog and both bundles as an immutable
`data-<version>` GitHub Release, and refreshes the moving `data-latest` release
tag that the server and Dockerfile use as the default catalog URL. Data releases
are independent of PyPI releases. Current clients use the `data-latest` tag above,
never GitHub's latest-release pointer; server releases pass `--latest=false` so
that pointer stays on data releases for older clients that still resolve the
catalog through it.

See [Data bundle format](bundles.md) for the artifact contract.
