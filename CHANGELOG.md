# Changelog

## Unreleased

- Docker builds accept `FORTRAN_MCP_DATA_BUNDLES=core` to build a lexical-only image without the
  semantic extra, embedding model, or semantic data package.

## 0.5.0

- MCP search applies document type, authority, and topic filters before ranking, so matching
  passages are no longer dropped by the unfiltered result cutoff. All three ignore case.
- `fortran-mcp search` also accepts `--document-type`, `--authority`, and `--topic`.
- Preserve stdlib experimental-status warnings in rebuilt data bundles.
- Lexical search recognizes ordering phrases such as "from smallest to largest" as a direction.
- Fixed a race that could cause checksum failures when installing data during a release.
- Data bundles declare server compatibility by index format (`>=0.4.0,<1.0.0`) instead of the
  building package version, so 0.4.x servers can install bundles built by 0.5.0.
- Removed `fortran-mcp data verify`: `doctor` now accepts `--data-dir`, prints verification
  errors for invalid installed bundles, and exits non-zero in that case.

## 0.4.0

- Added LLVM Flang 23.1.8 documentation as a source tagged `compiler="flang"`, covering user-facing
  extensions, standards support, driver options, preprocessing, and directives. Raised the ingestion
  download limit from 128 MiB to 192 MiB to accommodate the pinned LLVM source archive. The toctree
  index page and the unrendered release-notes template are excluded from chunking, and the Flang
  benchmark cases use body-verified terms, with eight added for previously untested documents and
  one for the Fortran 2023 status table.
- Added LFortran 0.71.0 documentation as a source tagged `compiler="lfortran"`, covering the user
  guide and man-page compiler options, standards, extensions, interactive evaluation, and string
  allocation. The auto-generated `progress.md` status table is excluded from chunking.
- Reworked Fortitude 0.9.2 ingestion with a deterministic `fortitude-rules` converter that keeps each
  rule as one self-contained passage, compacts the rule index, and pins citations to the
  commit-pinned upstream sources because every published Read the Docs `.html` citation returned
  404. Fortitude chunks drop from 491 to 207, its benchmark cases now use body-verified terms (a
  fixed-form case that no page answered is replaced), and nine cases were added across rule pages
  and the index.
- Hybrid search now answers an unfiltered question when lexical and semantic search rank the same
  passage first, instead of returning nothing because the top semantic score is below the abstention
  threshold. On the reviewed benchmark this recovers three cases at rank one with no losses and
  negative-query accuracy unchanged; accepting agreement anywhere in the top three was measured and
  rejected because it answers three out-of-scope questions.
- Benchmark cases now pass only when every expected term appears in the passage body; text inherited
  from ancestor headings no longer counts, and an expected heading must match whole words rather than
  a fragment of a longer heading. No reviewed pass changes; three rank entries move off passages
  that satisfied an expectation only through a heading.
- Expected terms and term groups now match across line wraps because passage whitespace is
  normalized before matching; no checked-in result changes.
- Tightened five benchmark expectations that let weaker passages pass: the COMMON-block migration
  question now requires wording that marks the feature obsolete instead of matching f2py's Python
  wrapper page, the coarray event and team questions require the notes that explain the mechanism
  instead of link lists and a compiler status table, and the incremental-migration and generic
  distinguishability questions require terms found only in passages that answer them. Lexical and
  hybrid pass counts are unchanged with better ranks; semantic loses one pass that rested on a
  passage calling the standard's rules inadequate.
- Made the 15 ecosystem discovery questions source-neutral, so each accepts any package the corpus
  lists for the need instead of requiring one package from one list, and added three questions for
  needs only Beliavsky's list covers (Gnuplot plotting, TOML parsing, image files). The coarray team
  question is split into FORM TEAM and CHANGE TEAM because no passage explains both. The package
  lists' unique passes now show what each list alone contributes (Beliavsky 8 to 4, package-index
  additions 7 to 6), and eight needs are answerable by either list or by fpm's own documentation.
- The source contribution report now splits each source's unique passes into source-neutral and
  source-pinned cases (`open_unique_passes` in the JSON, `Open` and `Pinned` columns in the reviewed
  summary), because a case that names its expected source is unique by construction. Of 154 unique
  lexical passes, 20 are source-neutral and spread across seven sources.
- Data installs and Docker builds now resolve the catalog from the moving `data-latest` release tag
  instead of GitHub's latest-release pointer, so publishing a server release no longer breaks them.
- Code blocks larger than the 1,600-character chunk cap now split at blank lines inside the fence
  with balanced language fences on every piece and exact source line ranges. Literal-include blocks
  stay whole and are always expanded once per directive.
- Chunk cuts keep a short paragraph that introduces a quotation, list, or table with that block
  instead of leaving the introduction at the end of the previous chunk, so quoted rules and tables
  retain their subject. The rule moves 55 lead-in paragraphs across 12 sources, changing 64
  existing chunk-end boundaries and adding one chunk, with no benchmark pass changes. Paragraphs
  that continue the preceding list item, contain list or fence lines, or precede a numbered
  section title are left in place.
- Semantic index rebuilds now reuse stored vectors for unchanged embedded passage text even when
  chunk IDs shift with source line coordinates, so coordinate-only churn does not force re-embedding.
- Fixed broken or unpinned documentation citations for fpm (excluding Sphinx `conf.py` from chunking),
  Fypp (commit-pinned upstream `docs/fypp.rst`), and Open MPI Fortran 2008 examples (commit-pinned
  upstream `.f90` files via `citation_overrides`).
- Reworked stdlib v0.8.1 ingestion with a deterministic `stdlib-specs` converter that expands its
  `example/` snippets into real Fortran code and keeps each procedure's syntax, arguments, and
  example together, cutting stdlib chunks by 58% while adding 14 stdlib benchmark cases and improving
  unique retrieval coverage. Re-swept the hybrid concentrated-evidence abstention bounds (now 4
  results and 0.25 ratio) for the new chunk shape while keeping negative-query accuracy at 1.00.

## 0.3.0

- Renamed the `version` search filter to `source_version` (CLI `--source-version`) so source
  document releases are not confused with compiler or Fortran-standard versions.
- Added `fortran-mcp search`, a terminal search command using the configured provider with
  source ID, compiler, source version, and Fortran-standard filters and optional JSON output.
- Added a `read_fortran_chunk` MCP tool that returns one exact passage by the chunk ID from a
  search result, alongside the existing chunk resource.
- Added a Dockerfile for an Ubuntu 26.04 image that serves every search provider offline, with
  bundled data, embedding model, and license notices. Lexical is the default;
  `--build-arg FORTRAN_MCP_SEARCH_PROVIDER` selects another. A from-source build mode compiles the
  required GNU Texinfo 7.3. CI builds the image and runs the end-to-end tests in
  `tests/test_docker.py`.
- Semantic and hybrid search now reject a cached embedding model at a known different revision
  instead of silently mixing weights. The reviewed repository and revision live in
  `fortran_mcp.semantic`, and the Docker build cross-checks its model arguments against them.
- Search filters no longer exclude sources that are untagged for a compiler or Fortran standard,
  `source_version` accepts a dotted family prefix (`16.2` matches `16.2.0`), and `fortran_version`
  accepts standard shorthands (`2018` and `F2018` match `Fortran 2018`). This fixes empty
  results for queries such as `compiler="ifx"` on general language questions.

## 0.2.0

- Breaking: `--transport` is gone. `fortran-mcp` serves stdio and `fortran-mcp serve` serves
  Streamable HTTP.
- Breaking: bundle and catalog schema 2 replaces the per-bundle `bundle_version` with the release
  `data_version`, so a catalog and its bundles must record the same data version.
- Breaking: the core index is `fortran-mcp-core.db`. Installations made with 0.1.0 are not
  recognised; remove them with `fortran-mcp data remove semantic` and `fortran-mcp data remove
  core`, then let them download again.
- Added automatic data installation on first run when no data is present, downloading semantic
  data only when the configured provider needs it and the embedding runtime is available.
  `FORTRAN_MCP_AUTO_INSTALL` and `FORTRAN_MCP_CATALOG` control it.
- Added `fortran-mcp data install --bundle` to install a local or explicit-URL bundle without a
  catalog.
- Added `fortran-mcp data verify` detail and an actionable message when an installed manifest is
  invalid; `doctor` now summarises and points to `data verify`.
- Changed `fortran-mcp data remove` to run without a confirmation prompt.

## 0.1.0

First public release.

- Added the compact 23-source cited Fortran corpus and measured retrieval benchmark.
- Added lexical, optional semantic, and hybrid search providers.
- Added deterministic core and semantic bundles with verified catalog installation.
- Added first-run diagnostics, installed-client guidance, and a reviewed source synchronization
  workflow.
- Compacted low-information documentation sections and excluded a redundant generated keyword
  index, reducing chunk count by 28% while preserving the original benchmark passes.
- Expanded the retrieval suite with compiler-neutral modern-language cases and authority labels,
  and added reproducible leave-one-source-out contribution analysis.
