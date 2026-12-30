# Fortran MCP

[![CI](https://github.com/minhqdao/fortran-mcp/actions/workflows/ci.yml/badge.svg)](https://github.com/minhqdao/fortran-mcp/actions/workflows/ci.yml)
[![PyPI](https://img.shields.io/pypi/v/fortran-mcp.svg)](https://pypi.org/project/fortran-mcp/)
[![MCP](https://img.shields.io/badge/MCP-2.0-2F4F8G?labelColor=1a1a2e&color=0f4c81)](https://spec.modelcontextprotocol.io/)
[![RAG](https://img.shields.io/badge/RAG-cited%20retrieval-0e7c7b)](https://github.com/minhqdao/fortran-mcp)
[![Search](https://img.shields.io/badge/search-lexical%20+%20semantic%20+%20hybrid-0f4c81)](https://github.com/minhqdao/fortran-mcp/blob/main/benchmarks/results/)
[![Sources](https://img.shields.io/badge/sources-25-c88603?logo=gitbook&logoColor=white)](https://github.com/minhqdao/fortran-mcp/blob/main/docs/sources.toml)
[![License](https://img.shields.io/badge/License-MIT-blue.svg)](https://github.com/minhqdao/fortran-mcp/blob/main/LICENSE)

Use Fortran MCP to improve AI-assisted Fortran development with cited documentation on language features, compiler behavior, build systems, and the wider ecosystem.

It supports lexical search (matching words), semantic search (matching meaning), and hybrid search (combining both), returning relevant passages with source attribution, version information, and links to the original documentation.

## Installation

### Native

Requires Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
uv tool install fortran-mcp
```

Semantic and hybrid search require additional dependencies:

```bash
uv tool install "fortran-mcp[semantic]"
```

Data bundles are installed automatically on first run. You can also install them beforehand to avoid an initial delay:

```bash
fortran-mcp data install core       # for lexical search
fortran-mcp data install semantic   # for semantic and hybrid search
```

Check installation:

```bash
fortran-mcp doctor
```

### Docker

The image bundles both the core and semantic data packages, including the embedding model, and uses lexical search by default. See [docs/docker.md](docs/docker.md) for build and run options.

```bash
docker build -t fortran-mcp .
docker run -d -p 127.0.0.1:1957:1957 fortran-mcp   # http://localhost:1957/mcp
```

For a lean lexical-only image:

```bash
docker build --build-arg FORTRAN_MCP_DATA_BUNDLES=core -t fortran-mcp .
```

## Client Setup

<details>
<summary>Claude Code</summary>

Lexical search (default):

```bash
claude mcp add --scope user fortran-mcp -- fortran-mcp
```

Semantic search:

```bash
claude mcp add --scope user fortran-mcp --env FORTRAN_MCP_SEARCH_PROVIDER=semantic -- fortran-mcp
```

Hybrid search:

```bash
claude mcp add --scope user fortran-mcp --env FORTRAN_MCP_SEARCH_PROVIDER=hybrid -- fortran-mcp
```

Remove an existing entry before changing the search mode:

```bash
claude mcp remove --scope user fortran-mcp
```

</details>

<details>
<summary>Codex</summary>

Lexical search (default):

```bash
codex mcp add fortran-mcp -- fortran-mcp
```

Semantic search:

```bash
codex mcp add fortran-mcp --env FORTRAN_MCP_SEARCH_PROVIDER=semantic -- fortran-mcp
```

Hybrid search:

```bash
codex mcp add fortran-mcp --env FORTRAN_MCP_SEARCH_PROVIDER=hybrid -- fortran-mcp
```

</details>

<details>
<summary>OpenCode</summary>

Lexical search (default):

```bash
opencode mcp add fortran-mcp --global -- fortran-mcp
```

Semantic search:

```bash
opencode mcp add fortran-mcp --global --env FORTRAN_MCP_SEARCH_PROVIDER=semantic -- fortran-mcp
```

Hybrid search:

```bash
opencode mcp add fortran-mcp --global --env FORTRAN_MCP_SEARCH_PROVIDER=hybrid -- fortran-mcp
```

</details>

### Hosted Endpoint

A public Streamable HTTP endpoint is available for convenience. It only supports lexical search and does not guarantee availability.

On Claude Web: *Settings* → *Connectors* → *Add custom connector*:

```
https://minh.alwaysdata.net/fortran-mcp
```

## Command reference

| Command                               | Description                                                                                                                     |
| ------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------- |
| `fortran-mcp`                         | Start the stdio MCP server.                                                                                                     |
| `fortran-mcp serve`                   | Start the HTTP server (`--host`, `--port`, `--path`, `--allowed-host`).                                                         |
| `fortran-mcp search <query>`          | Search installed docs with MCP's filters. Run `fortran-mcp search --help` for options.                                         |
| `fortran-mcp doctor`                  | Show configuration and verify installed data (`--data-dir`, `--json`); exits non-zero if an installed package is invalid.       |
| `fortran-mcp data install <package>`  | Download and install `core` or `semantic` from the release catalog or a local bundle (`--catalog`, `--bundle`, `--data-dir`).   |
| `fortran-mcp data remove <package>`   | Remove an installed `core` or `semantic` package (`--data-dir`).                                                                |
| `fortran-mcp source list`             | List reviewed sources with versions and provenance. Use `--json` for machine-readable output.                                   |
| `fortran-mcp source sync <source>...` | Download reviewed sources and rebuild their chunks and lexical index. Accepts one or more source IDs or `--all` (`--data-dir`). |

## Development

```bash
git clone https://github.com/minhqdao/fortran-mcp.git
cd fortran-mcp
uv sync
uv run fortran-mcp
```

See [CONTRIBUTING.md](CONTRIBUTING.md) for development and testing instructions.

## Sources

Fortran MCP uses a curated collection of Fortran documentation, references,
examples, and tools. Each source is pinned to a specific revision and included
under its applicable license.

| Source | License |
| --- | --- |
| [Fortran Package Manager documentation website](https://github.com/fortran-lang/fpm-docs/tree/5097350c24ea7b5ceec233714f5a2604f79d0c02/pages) | MIT |
| [Fortran Standard Library specifications](https://github.com/fortran-lang/stdlib/tree/v0.8.1/doc/specs) | MIT |
| [GNU Fortran Compiler manual](https://gcc.gnu.org/git/?p=gcc.git;a=tree;f=gcc/fortran;hb=releases/gcc-16.2.0) | GFDL-1.3-or-later |
| [LLVM Flang documentation](https://github.com/llvm/llvm-project/tree/8bd1f7f0e77138b8a5a310dd1d74e74510aa32a3/flang/docs) | Apache-2.0 WITH LLVM-exception |
| [LFortran documentation](https://github.com/lfortran/lfortran/tree/78ac7d0837b283abbc104dc477727ed1f7f98f57/doc) | BSD-3-Clause |
| [CMake documentation for Fortran projects](https://github.com/Kitware/CMake/tree/v4.4.0/Help) | BSD-3-Clause |
| [Fortran-lang intrinsic procedures reference](https://github.com/fortran-lang/webpage/tree/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/intrinsics) | MIT AND GFDL-1.2-or-later |
| [Fortran-lang quickstart tutorial](https://github.com/fortran-lang/webpage/tree/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/quickstart) | MIT |
| [Fortran-lang best practices](https://github.com/fortran-lang/webpage/tree/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/best_practices) | MIT |
| [Fortran-lang object-oriented programming guide](https://github.com/fortran-lang/webpage/tree/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/oop_features_in_fortran) | MIT |
| [Fortran-lang Fortran 95 language reference](https://github.com/fortran-lang/webpage/tree/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/f95_features) | CC-BY-SA-4.0 |
| [Fortran-lang build, link, and distribution guide](https://github.com/fortran-lang/webpage/tree/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/building_programs) | MIT |
| [Fortran-lang Python–Fortran Rosetta Stone](https://github.com/fortran-lang/webpage/blob/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/rosetta_stone.md) | MIT |
| [Fortran-lang floating-point comparison guide](https://github.com/fortran-lang/webpage/blob/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/source/learn/Floating_Point_Numbers_comparison.md) | MIT |
| [OpenMP 6.0.1 Fortran examples](https://github.com/OpenMP/Examples/tree/v6.0.1) | OpenMP-Examples |
| [Fortran-focused GNU Make 4.4.1 manual extracts](https://git.savannah.gnu.org/cgit/make.git/tree/doc/make.texi?h=4.4.1) | GFDL-1.3-or-later |
| [NumPy 2.5.2 F2PY user guide and reference](https://github.com/numpy/numpy/tree/v2.5.2/doc/source/f2py) | BSD-3-Clause |
| [Fypp 3.2 documentation](https://github.com/aradi/fypp/tree/b8dd58b946a0165a95f5630bfa8b45b1509d0dac/docs) | BSD-2-Clause |
| [Open MPI 5.0.10 Fortran routine reference](https://github.com/open-mpi/ompi/tree/v5.0.10/docs/man-openmpi/man3) | BSD-3-Clause-Open-MPI |
| [Fortitude 0.9.2 linter rules and usage reference](https://github.com/PlasmaFAIR/fortitude/tree/eb0f0c464859c6a6c4f91e4f97e36d26ddcb6947/docs) | MIT |
| [Selected Codee Open Catalog Fortran safety and performance guidelines](https://github.com/codee-com/open-catalog/tree/12c507e3f4136093139c8b004233b6001ed6963e/Checks) | Apache-2.0 |
| [Old programming idioms explained](https://github.com/arjenmarkus/old-programming-idioms/tree/bcb10375153bcdd104f247d23eb1f32ee6c1424d/src) | MIT |
| [PRIMA behavior-preserving Fortran modernization case study](https://github.com/libprima/prima/blob/1d76fb88aeffb427cd17ed1e9d0d3b34f414913f/README.md) | BSD-3-Clause |
| [Beliavsky list of fpm-compatible Fortran projects](https://github.com/Beliavsky/Fortran-packages-list/tree/13f715138fd1640b44d4d13ef4818f7d8b9340e0) | MIT |
| [Fortran-lang package index additions](https://github.com/fortran-lang/webpage/blob/36d35714a4bc4e7d77183ecdfe09ed7107f3fff2/data/package_index.yml) | MIT |

New sources should address gaps in coverage or improve retrieval quality on
realistic benchmark questions. They must be legally redistributable and justify
their storage costs and impact on search results.

Public availability alone does not grant redistribution rights, particularly
for standards, books, and vendor manuals.

## License

The server software is licensed under the [MIT License](LICENSE).

Documentation sources retain their original copyrights and licenses; see
[`docs/licenses/`](docs/licenses/).
