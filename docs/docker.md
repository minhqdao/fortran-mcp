# Docker

The repository `Dockerfile` builds an Ubuntu 26.04 LTS image that serves Fortran MCP with lexical
search by default, as a native installation does. By default the image contains the server, the
semantic runtime, the `BAAI/bge-small-en-v1.5` embedding model, and both data packages, so every
search provider works without network access at runtime. It runs as an unprivileged user.

## Build

```bash
docker build -t fortran-mcp .
```

The Dockerfile works with BuildKit and with the legacy builder, which Docker before 23.0 uses by
default, so it builds on Docker 20.10 and newer.

To make semantic or hybrid search the image's default, build with
`--build-arg FORTRAN_MCP_SEARCH_PROVIDER=hybrid` (or `semantic`). Lexical ranks best on the
reviewed retrieval benchmark; hybrid is better at returning nothing when the corpus does not cover
a question.

By default the build installs the published core and semantic bundles from the current data
release (`data-latest`, a moving tag refreshed by the data release workflow), verifying their
checksums. Pin a specific release with
`--build-arg FORTRAN_MCP_CATALOG=https://github.com/minhqdao/fortran-mcp/releases/download/<tag>/catalog.json`
(for example `data-2026.10.2`).

`FORTRAN_MCP_DATA_BUNDLES` selects which data packages the image installs: `core,semantic` by
default, or `core` for a lean lexical-only image. A `core` build skips the `semantic` extra, the
embedding model download and notice, and the semantic bundle, and cannot run semantic or hybrid
search (at build time or through a runtime `FORTRAN_MCP_SEARCH_PROVIDER` override):

```bash
docker build --build-arg FORTRAN_MCP_DATA_BUNDLES=core -t fortran-mcp-lexical .
```

To build both indexes from the pinned sources in `docs/sources.toml` instead, as the data release
workflow does:

```bash
docker build --build-arg FORTRAN_MCP_DATA=source -t fortran-mcp .
```

This downloads every reviewed source and embeds the corpus, so it takes several minutes. The
build compiles GNU Texinfo 7.3, verified by checksum, because the gfortran and GNU Make converters
require exactly that version and Ubuntu ships an older `makeinfo`. Set
`--build-arg FORTRAN_MCP_DATA_VERSION=YYYY.MM.N` to label the locally built bundles.

## Run over HTTP

```bash
docker run -d --name fortran-mcp -p 127.0.0.1:1957:1957 fortran-mcp
claude mcp add --scope user --transport http fortran-mcp http://localhost:1957/mcp
```

The HTTP transport has no authentication. Keep the port bound to localhost or put the container
behind a reverse proxy that provides TLS and access control.

DNS-rebinding protection accepts only `localhost`, `127.0.0.1`, and `[::1]` Host headers, on any
port, and rejects others with HTTP 421. To serve another hostname, replace the default command. This
also replaces the default hosts, so list every host you need:

```bash
docker run -d -p 1957:1957 fortran-mcp \
  fortran-mcp serve --host 0.0.0.0 --port 1957 \
  --allowed-host mcp.example.org --allowed-host 'localhost:*'
```

The health check probes port 1957 inside the container. If you change `--port`, the container
reports as unhealthy.

## Run over stdio

MCP clients can launch the container directly:

```bash
claude mcp add --scope user fortran-mcp -- \
  docker run -i --rm --network none fortran-mcp fortran-mcp
```

## Options

- Override the image's default provider for one container with
  `-e FORTRAN_MCP_SEARCH_PROVIDER=hybrid`, `semantic`, or `lexical`. Semantic and hybrid require
  the `semantic` data package in the image.
- For a read-only root filesystem, add `--read-only --tmpfs /tmp`. The embedding runtime needs a
  writable temporary directory.
- Run other commands with `docker run --rm fortran-mcp fortran-mcp doctor`.

The data packages' license notices are in `/opt/fortran-mcp/data/licenses/`. Images that include
the embedding model also ship its notice in `/usr/share/doc/fortran-mcp/model-licenses/` (empty
for a `core`-only image). Keep them with any redistributed image. The build fails if the
downloaded model revision differs from the one in `docs/model-licenses/`, so review the upstream
license before updating the `EMBEDDING_MODEL_*` build arguments and the matching
`DEFAULT_MODEL_REPOSITORY` / `DEFAULT_MODEL_REVISION` constants in `src/fortran_mcp/semantic.py`.

## Test an image

```bash
FORTRAN_MCP_DOCKER_IMAGE=fortran-mcp uv run pytest tests/test_docker.py
```

These opt-in tests check unprivileged startup, the default provider and data readiness, the model
license notice, offline stdio search for each provider on a read-only root, and HTTP search, hybrid
abstention, and Host-header rejection. Set `FORTRAN_MCP_DOCKER_PROVIDER` when testing an image
built with another default provider, or `FORTRAN_MCP_DOCKER_BUNDLES=core` for a
`FORTRAN_MCP_DATA_BUNDLES=core` image (which skips the semantic-dependent tests and checks that
only lexical data is present). Without `FORTRAN_MCP_DOCKER_IMAGE`, pytest skips them. CI builds
the default image and runs them on every push to `main` and every pull request.
