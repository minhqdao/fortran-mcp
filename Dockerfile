# syntax=docker/dockerfile:1
#
# Fortran MCP server with lexical, semantic, and hybrid search. Lexical is the default, as in
# a native installation; set another with --build-arg FORTRAN_MCP_SEARCH_PROVIDER=hybrid.
# Build a lean lexical-only image with --build-arg FORTRAN_MCP_DATA_BUNDLES=core.
#
#   docker build -t fortran-mcp .
#   docker run --rm -p 127.0.0.1:1957:1957 fortran-mcp
#
# See docs/docker.md for data modes, stdio use, and accepted Host headers.

# Ubuntu 26.04 LTS base image. The tag and apt packages are mutable, so builds are not
# bit-for-bit reproducible; pin the base image digest and packages if that is required.
ARG UBUNTU_VERSION=26.04
ARG UV_VERSION=0.13.9
ARG FORTRAN_MCP_DATA_BUNDLES=core,semantic

FROM ghcr.io/astral-sh/uv:${UV_VERSION} AS uv

FROM ubuntu:${UBUNTU_VERSION} AS base
ARG FORTRAN_MCP_DATA_BUNDLES
ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    PYTHONUNBUFFERED=1
RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates python3 tini \
    && rm -rf /var/lib/apt/lists/*
RUN case "${FORTRAN_MCP_DATA_BUNDLES}" in \
        core|core,semantic|semantic,core) ;; \
        *) echo "FORTRAN_MCP_DATA_BUNDLES must be 'core' or 'core,semantic'" >&2; exit 1 ;; \
    esac

# Lean server environment: the package and, when the semantic bundle is selected,
# its semantic extra plus the embedding model.
FROM base AS builder
ARG FORTRAN_MCP_DATA_BUNDLES
COPY --from=uv /uv /usr/local/bin/uv
ENV UV_COMPILE_BYTECODE=1 \
    UV_LINK_MODE=copy \
    UV_PYTHON=/usr/bin/python3 \
    UV_PYTHON_DOWNLOADS=never \
    UV_NO_CACHE=1 \
    UV_PROJECT_ENVIRONMENT=/opt/fortran-mcp/venv \
    FASTEMBED_CACHE_PATH=/opt/fortran-mcp/models \
    PATH=/opt/fortran-mcp/venv/bin:$PATH
WORKDIR /src
COPY pyproject.toml uv.lock ./
RUN set -eu; \
    case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
        *,semantic,*) extra="--extra semantic" ;; \
        *) extra="" ;; \
    esac; \
    uv sync --locked --no-dev --no-install-project ${extra}; \
    mkdir -p /opt/fortran-mcp/models
# Download the embedding model before copying the sources so code changes reuse this layer.
# The repository and revision mirror DEFAULT_MODEL_REPOSITORY / DEFAULT_MODEL_REVISION in
# src/fortran_mcp/semantic.py (checked below); failing on any other revision keeps the notice
# in docs/model-licenses/ accurate for the files actually redistributed.
ARG EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
ARG EMBEDDING_MODEL_REPOSITORY=Qdrant/bge-small-en-v1.5-onnx-Q
ARG EMBEDDING_MODEL_REVISION=aa8f8b060edb00e03bfdd08813a2949946c8ba55
RUN set -eu; \
    case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
    *,semantic,*) \
        python -c "import sys; from fastembed import TextEmbedding; TextEmbedding(sys.argv[1])" \
            "${EMBEDDING_MODEL}"; \
        cache="${FASTEMBED_CACHE_PATH}/models--$(echo "${EMBEDDING_MODEL_REPOSITORY}" | sed 's|/|--|')"; \
        revision="$(cat "$cache/refs/main" 2>/dev/null || echo missing)"; \
        if [ "$revision" != "${EMBEDDING_MODEL_REVISION}" ]; then \
            echo "Expected ${EMBEDDING_MODEL_REPOSITORY} revision ${EMBEDDING_MODEL_REVISION}," \
                "downloaded $revision. Review its license, update docs/model-licenses/," \
                "then these EMBEDDING_MODEL_* arguments and DEFAULT_MODEL_REPOSITORY /" \
                "DEFAULT_MODEL_REVISION in src/fortran_mcp/semantic.py." >&2; \
            exit 1; \
        fi \
        ;; \
    esac
COPY README.md LICENSE ./
COPY src ./src
COPY docs/sources.toml ./docs/sources.toml
COPY docs/licenses ./docs/licenses
RUN set -eu; \
    case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
        *,semantic,*) extra="--extra semantic" ;; \
        *) extra="" ;; \
    esac; \
    uv sync --locked --no-dev --no-editable ${extra}
# The model notice ships only with the embedding model; a core-only image gets an empty directory.
COPY docs/model-licenses /opt/fortran-mcp/model-licenses
# Fail the build if the pinned model or revision drifts from the server's constants.
RUN set -eu; \
    case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
    *,semantic,*) \
        HF_HUB_OFFLINE=1 python -c \
            "import sys; from fortran_mcp.semantic import FastEmbedModel, DEFAULT_MODEL, \
             DEFAULT_MODEL_REPOSITORY, DEFAULT_MODEL_REVISION; \
             assert sys.argv[1:4] == [DEFAULT_MODEL, DEFAULT_MODEL_REPOSITORY, DEFAULT_MODEL_REVISION], \
             'Dockerfile model args differ from semantic.py constants'; \
             FastEmbedModel().embed_query('fortran')" \
            "${EMBEDDING_MODEL}" "${EMBEDDING_MODEL_REPOSITORY}" "${EMBEDDING_MODEL_REVISION}" \
        ;; \
    *) \
        rm -rf /opt/fortran-mcp/model-licenses; \
        mkdir -p /opt/fortran-mcp/model-licenses; \
        ;; \
    esac; \
    chmod -R a+rX,go-w /opt/fortran-mcp

# Install or build the data in one stage chosen by a shell switch, not by FROM data-${ARG}:
# the legacy builder (Docker < 23 without BuildKit) builds every stage, so a separate
# source stage would always run.
#   release: install the published, checksum-verified bundles selected by
#            FORTRAN_MCP_DATA_BUNDLES (core, or core and semantic).
#   source:  rebuild the selected bundles from the pinned sources in docs/sources.toml,
#            mirroring the data release workflow: sync every reviewed source, build the
#            selected indexes, package them as bundles with their license notices, and
#            install the bundles.
# The gfortran and GNU Make converters require exactly GNU Texinfo 7.3, but Ubuntu ships an
# older makeinfo, so the source mode builds the release tarball, pinned by its SHA-256 (the
# upstream GPG signature from the Texinfo maintainer was checked when pinning). libcrypt-dev
# lets the Perl XS extensions build, as in the data release workflow. Converters need the
# ingest extra, which is installed into /opt/ingest to keep it out of the runtime environment.
FROM builder AS data
ARG FORTRAN_MCP_DATA_BUNDLES
ARG FORTRAN_MCP_DATA=release
# data-latest is the moving data pointer maintained by publish-data.yml; GitHub's
# latest-release pointer moves to server releases and has no catalog asset.
ARG FORTRAN_MCP_CATALOG=https://github.com/minhqdao/fortran-mcp/releases/download/data-latest/catalog.json
ARG FORTRAN_MCP_DATA_VERSION=0000.00.0
ARG TEXINFO_VERSION=7.3
ARG TEXINFO_SHA256=51f74eb0f51cfa9873b85264dfdd5d46e8957ec95b88f0fb762f63d9e164c72e
RUN set -eux; \
    data_dir=/opt/fortran-mcp/data; \
    case "${FORTRAN_MCP_DATA}" in \
    release) \
        for role in core semantic; do \
            case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
                *,${role},*) \
                    fortran-mcp data install "$role" --catalog "${FORTRAN_MCP_CATALOG}" \
                        --data-dir "$data_dir"; \
                    ;; \
            esac; \
        done; \
        ;; \
    source) \
        apt-get update; \
        apt-get install -y --no-install-recommends \
            curl gcc libc6-dev libcrypt-dev libncurses-dev make perl xz-utils; \
        rm -rf /var/lib/apt/lists/*; \
        mkdir /tmp/texinfo; \
        cd /tmp/texinfo; \
        curl -fsSLo texinfo.tar.xz \
            "https://ftp.gnu.org/gnu/texinfo/texinfo-${TEXINFO_VERSION}.tar.xz"; \
        echo "${TEXINFO_SHA256}  texinfo.tar.xz" | sha256sum -c -; \
        tar -xf texinfo.tar.xz --strip-components=1; \
        ./configure --prefix=/opt/texinfo --disable-nls; \
        make -j"$(nproc)"; \
        make install; \
        cd /src; \
        rm -rf /tmp/texinfo; \
        /opt/texinfo/bin/makeinfo --version | head -n 1 \
            | grep -Fx "texi2any (GNU texinfo) ${TEXINFO_VERSION}"; \
        export PATH="/opt/texinfo/bin:$PATH" FORTRAN_MCP_DATA_DIR=/work/data; \
        case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
            *,semantic,*) ingest_extra="--extra semantic" ;; \
            *) ingest_extra="" ;; \
        esac; \
        UV_PROJECT_ENVIRONMENT=/opt/ingest \
            uv sync --locked --no-dev --no-editable --extra ingest ${ingest_extra}; \
        /opt/ingest/bin/fortran-mcp source sync --all --data-dir /work/data; \
        case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
            *,semantic,*) /opt/ingest/bin/fortran-mcp-semantic-index ;; \
        esac; \
        for role in core semantic; do \
            case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
                *,${role},*) \
                    /opt/ingest/bin/fortran-mcp-bundle build "$role" \
                        --output "/work/fortran-mcp-$role.zip" --data-dir /work/data \
                        --license-dir docs/licenses --data-version "${FORTRAN_MCP_DATA_VERSION}"; \
                    fortran-mcp data install "$role" --bundle "/work/fortran-mcp-$role.zip" \
                        --data-dir "$data_dir"; \
                    ;; \
            esac; \
        done; \
        ;; \
    *) \
        echo "FORTRAN_MCP_DATA must be 'release' or 'source', not '${FORTRAN_MCP_DATA}'" >&2; \
        exit 1; \
        ;; \
    esac; \
    fortran-mcp doctor --data-dir "$data_dir"; \
    chmod -R a+rX,go-w "$data_dir"

FROM base AS runtime
LABEL org.opencontainers.image.title="Fortran MCP" \
      org.opencontainers.image.description="MCP server for cited Fortran documentation" \
      org.opencontainers.image.source="https://github.com/minhqdao/fortran-mcp" \
      org.opencontainers.image.licenses="MIT"
RUN groupadd --system fortran-mcp \
    && useradd --system --gid fortran-mcp --no-create-home --home-dir /nonexistent \
        --shell /usr/sbin/nologin fortran-mcp
COPY --from=builder /opt/fortran-mcp/venv /opt/fortran-mcp/venv
COPY --from=builder /opt/fortran-mcp/models /opt/fortran-mcp/models
COPY --from=data /opt/fortran-mcp/data /opt/fortran-mcp/data
COPY LICENSE /usr/share/doc/fortran-mcp/LICENSE
COPY --from=builder /opt/fortran-mcp/model-licenses /usr/share/doc/fortran-mcp/model-licenses
# COPY keeps build-context permissions, which may be private; --chmod needs BuildKit.
RUN chmod -R a+rX,go-w /usr/share/doc/fortran-mcp
# Default search provider. With both bundles installed, containers can still override it with
# -e FORTRAN_MCP_SEARCH_PROVIDER. A core-only image is limited to lexical search.
ARG FORTRAN_MCP_DATA_BUNDLES
ARG FORTRAN_MCP_SEARCH_PROVIDER=lexical
RUN set -eu; \
    case "${FORTRAN_MCP_SEARCH_PROVIDER}" in \
        lexical|semantic|hybrid) ;; \
        *) \
            echo "FORTRAN_MCP_SEARCH_PROVIDER must be lexical, semantic, or hybrid," \
                "not '${FORTRAN_MCP_SEARCH_PROVIDER}'" >&2; \
            exit 1; \
            ;; \
    esac; \
    case "${FORTRAN_MCP_SEARCH_PROVIDER}" in \
        lexical) ;; \
        *) \
            case ",${FORTRAN_MCP_DATA_BUNDLES}," in \
                *,semantic,*) ;; \
                *) \
                    echo "FORTRAN_MCP_SEARCH_PROVIDER=${FORTRAN_MCP_SEARCH_PROVIDER} requires" \
                        "'semantic' in FORTRAN_MCP_DATA_BUNDLES" >&2; \
                    exit 1; \
                    ;; \
            esac ;; \
    esac
ENV PATH=/opt/fortran-mcp/venv/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    FORTRAN_MCP_DATA_DIR=/opt/fortran-mcp/data \
    FORTRAN_MCP_SEARCH_PROVIDER=${FORTRAN_MCP_SEARCH_PROVIDER} \
    FASTEMBED_CACHE_PATH=/opt/fortran-mcp/models \
    HF_HUB_OFFLINE=1
USER fortran-mcp
WORKDIR /tmp
EXPOSE 1957
# No --start-interval: it needs Docker 25+, and older daemons reject the Dockerfile.
HEALTHCHECK --interval=10s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python3", "-c", "import socket; socket.create_connection(('127.0.0.1', 1957), 3).close()"]
ENTRYPOINT ["/usr/bin/tini", "--"]
CMD ["fortran-mcp", "serve", "--host", "0.0.0.0", "--port", "1957", \
     "--allowed-host", "localhost:*", "--allowed-host", "127.0.0.1:*", \
     "--allowed-host", "[::1]:*"]
