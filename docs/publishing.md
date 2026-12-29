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

Run `Publish Data` with a `data_version` in `YYYY.MM.N` format. It rebuilds the
corpus, publishes `data-<version>`, then uploads and verifies version-named ZIPs
on `data-latest` before replacing its `catalog.json`. Never overwrite or delete
ZIPs on `data-latest`, including legacy names: cached catalogs still use them.
Use the versioned release URL if the moving catalog is briefly unavailable.

See [Data bundle format](bundles.md) for the artifact contract.

### Recover a failed `data-latest` update

Never rerun a published version, and wait for any in-flight publish to finish.
If `data-latest` already serves this version or a newer one, stop.

1. Download the versioned release's `catalog.json` and both ZIPs into one
   directory and run `fortran-mcp-catalog verify catalog.json` there.
2. Copy the ZIPs to versioned names in a new directory and build the moving
   catalog beside them:

   ```bash
   mkdir moving
   cp fortran-mcp-core.zip moving/fortran-mcp-core-<version>.zip
   cp fortran-mcp-semantic.zip moving/fortran-mcp-semantic-<version>.zip
   fortran-mcp-catalog build --data-version <version> --output moving/catalog.json \
     moving/fortran-mcp-core-<version>.zip moving/fortran-mcp-semantic-<version>.zip
   ```

3. Upload only missing ZIPs to `data-latest` (never `--clobber`). If an existing
   ZIP differs, stop and publish a new data version. Verify both public
   downloads byte for byte.
4. Upload `moving/catalog.json` as `catalog.json` with `--clobber`, then
   smoke-test `data install core` and `data install semantic` from the public
   `data-latest` catalog into a clean directory.
