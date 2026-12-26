# Source contribution report

Measured 2026-12-26 against the 155-case lexical suite, including seven LLVM Flang and twelve
LFortran-specific questions plus one `compiler="lfortran"` filter canary, with a 1,600-character
rendered chunk cap, expansion-aware literal-include sizing, and fence-balanced splits for oversized
code blocks. The complete 25-source corpus contains 6,118 chunks, produces a
13,094,912-byte installed lexical index and a 3,986,040-byte
compressed core bundle, and passes 139 cases. Baseline hit@10 is 0.959, MRR is
0.800, and mean local query latency was 7.04 ms.

The reproducible command is:

```bash
uv run fortran-mcp-contributions --data-dir data \
  --output benchmarks/results/source-contributions.json
```

The JSON report is intentionally generated on demand: it includes all case IDs and exact floating
point timings. This reviewed summary records the decisions and stable measurements without checking
in machine-specific timing noise.

`Core bytes` is the deterministic compressed core-bundle reduction when the source and its license
notice are omitted. `Index bytes` is the installed SQLite reduction. One semantic vector is stored
per chunk. `Unique` counts cases lost on omission whose matching baseline passage came from that
source. `Lost` also includes indirect cutoff/ranking losses. `Recovered` counts previously failing
cases that pass without the source. Rank changes count cases that still pass but move within the top
ten. Latency is the mean with that source omitted and is machine-specific.

| Source | Chunks/vectors | Core bytes | Index bytes | Unique | Lost | Recovered | Rank worse | Rank better | Omitted ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `beliavsky-fortran-packages-list` | 91 | 118810 | 278528 | 8 | 8 | 0 | 2 | 3 | 7.269 |
| `cmake-4.4.0-fortran-docs` | 117 | 82924 | 233472 | 5 | 5 | 0 | 3 | 4 | 6.905 |
| `codee-open-catalog-fortran-subset` | 43 | 31476 | 94208 | 5 | 5 | 0 | 0 | 3 | 7.015 |
| `fortitude-0.9.2-reference` | 491 | 204381 | 655360 | 8 | 8 | 0 | 5 | 6 | 6.622 |
| `fortran-lang-best-practices` | 42 | 48054 | 114688 | 1 | 1 | 0 | 0 | 2 | 6.925 |
| `fortran-lang-build-and-link-guide` | 60 | 79233 | 196608 | 1 | 1 | 1 | 3 | 5 | 6.912 |
| `fortran-lang-floating-point-guide` | 6 | 2284 | 8192 | 1 | 1 | 0 | 0 | 0 | 7.019 |
| `fortran-lang-fortran-95-reference` | 86 | 79789 | 204800 | 1 | 1 | 0 | 3 | 2 | 7.027 |
| `fortran-lang-intrinsics-reference` | 528 | 498937 | 1540096 | 3 | 3 | 0 | 2 | 11 | 6.232 |
| `fortran-lang-object-oriented-programming` | 63 | 75484 | 200704 | 1 | 1 | 0 | 3 | 4 | 6.954 |
| `fortran-lang-package-index-additions` | 35 | 46120 | 110592 | 7 | 7 | 0 | 0 | 4 | 7.324 |
| `fortran-lang-python-rosetta-stone` | 28 | 29855 | 81920 | 1 | 1 | 0 | 0 | 2 | 6.971 |
| `fortran-lang-quickstart` | 51 | 54523 | 131072 | 2 | 2 | 0 | 0 | 2 | 6.913 |
| `fpm-0.13.0-docs` | 250 | 163337 | 442368 | 8 | 8 | 0 | 2 | 4 | 6.658 |
| `fypp-3.2-manual` | 72 | 72608 | 172032 | 5 | 5 | 0 | 0 | 2 | 6.946 |
| `gfortran-16.2.0-manual` | 817 | 732103 | 2256896 | 8 | 9 | 0 | 6 | 9 | 6.129 |
| `gnu-make-4.4.1-build-reference` | 64 | 80705 | 208896 | 5 | 5 | 0 | 3 | 4 | 6.947 |
| `lfortran-0.71.0-docs` | 68 | 76484 | 172032 | 12 | 12 | 0 | 0 | 3 | 6.815 |
| `llvm-flang-23.1.8-docs` | 200 | 210683 | 503808 | 9 | 9 | 0 | 1 | 7 | 6.975 |
| `numpy-2.5.2-f2py-docs` | 148 | 158161 | 397312 | 5 | 5 | 1 | 1 | 3 | 6.828 |
| `old-fortran-programming-idioms` | 89 | 111716 | 274432 | 2 | 2 | 0 | 0 | 8 | 6.891 |
| `openmp-6.0.1-fortran-examples` | 551 | 558474 | 1667072 | 5 | 5 | 0 | 4 | 7 | 6.350 |
| `openmpi-5.0.10-fortran-reference` | 362 | 195598 | 704512 | 11 | 11 | 0 | 2 | 1 | 6.546 |
| `prima-modernization-case-study` | 3 | 6972 | 4096 | 2 | 2 | 0 | 0 | 0 | 7.099 |
| `stdlib-0.8.1-docs` | 1853 | 610312 | 2334720 | 8 | 8 | 1 | 7 | 9 | 5.874 |

## Unique cases

- `beliavsky-fortran-packages-list`: `ecosystem-automatic-differentiation`,
  `ecosystem-command-line-parser`,
  `ecosystem-date-time`,
  `ecosystem-json-parser`,
  `ecosystem-matplotlib-plotting`,
  `ecosystem-ode-solver`,
  `ecosystem-sqlite-bindings`,
  `ecosystem-unit-testing`
- `cmake-4.4.0-fortran-docs`: `cmake-check-fortran-source`,
  `cmake-fortran-c-interface`,
  `cmake-fortran-preprocess-source`,
  `cmake-openmp-fortran`,
  `cmake-source-filter`
- `codee-open-catalog-fortran-subset`: `codee-array-bounds`,
  `codee-conditional-initialization`,
  `codee-loop-unswitching`,
  `codee-uninitialized-output`,
  `codee-uninitialized-variable`
- `fortitude-0.9.2-reference`: `fortitude-common-block`,
  `fortitude-config-discovery`,
  `fortitude-fixed-form`,
  `fortitude-implicit-external`,
  `fortitude-invalid-tab`,
  `fortitude-mpi-module`,
  `fortitude-old-array-literal`,
  `fortitude-target-standard`
- `fortran-lang-best-practices`: `fortran-lang-allocatable-practice`
- `fortran-lang-build-and-link-guide`: `fortran-lang-link-objects`
- `fortran-lang-floating-point-guide`: `fortran-lang-floating-tolerance`
- `fortran-lang-fortran-95-reference`: `fortran-lang-assumed-shape`
- `fortran-lang-intrinsics-reference`: `fortran-lang-intrinsic-c-pointer`,
  `fortran-lang-intrinsics-source-filter`,
  `fortran-lang-move-alloc`
- `fortran-lang-object-oriented-programming`: `fortran-lang-type-extension`
- `fortran-lang-package-index-additions`: `ecosystem-automatic-differentiation-tool`,
  `ecosystem-design-patterns`,
  `ecosystem-netcdf-interface`,
  `ecosystem-parquet-io`,
  `ecosystem-pytorch-interface`,
  `ecosystem-source-formatter`,
  `ecosystem-yaml-parser`
- `fortran-lang-python-rosetta-stone`: `fortran-lang-python-array-indexing`
- `fortran-lang-quickstart`: `fortran-lang-do-concurrent`,
  `lfortran-filter-general-docs`
- `fpm-0.13.0-docs`: `fpm-clean-output`,
  `fpm-compile-commands`,
  `fpm-create-project`,
  `fpm-features-profiles`,
  `fpm-git-dependency`,
  `fpm-openmp-dependency`,
  `fpm-preprocessor-configuration`,
  `fpm-source-filter`
- `fypp-3.2-manual`: `fypp-command-line`,
  `fypp-include-path`,
  `fypp-line-folding-comments`,
  `fypp-line-number-markers`,
  `fypp-template-loop`
- `gfortran-16.2.0-manual`: `gfortran-argument-mismatch`,
  `gfortran-c-pointer`,
  `gfortran-coarray-events`,
  `gfortran-convert-unit`,
  `gfortran-dec-structures`,
  `gfortran-preprocessor-include`,
  `gfortran-source-filter`,
  `legacy-dec-structure-derived-type`
- `gnu-make-4.4.1-build-reference`: `gnu-make-automatic-variables`,
  `gnu-make-disable-parallel`,
  `gnu-make-fortran-implicit-rule`,
  `gnu-make-missing-separator`,
  `gnu-make-pattern-rule`
- `lfortran-0.71.0-docs`: `lfortran-c-compiler-override`,
  `lfortran-cell-magics`,
  `lfortran-cell-shadowing`,
  `lfortran-differences`,
  `lfortran-f-default-real8`,
  `lfortran-fast-safe-checks`,
  `lfortran-formatting`,
  `lfortran-gpu-fallback`,
  `lfortran-no-color`,
  `lfortran-standards`,
  `lfortran-string-allocation`,
  `lfortran-type-inference`
- `llvm-flang-23.1.8-docs`: `flang-drivers`,
  `flang-extensions-default`,
  `flang-gfortran-options`,
  `flang-preprocessing`,
  `flang-standard-violations`,
  `flang-standards-support`,
  `flang-unsupported-extensions`,
  `language-coarray-teams`,
  `language-generic-distinguishability`
- `numpy-2.5.2-f2py-docs`: `f2py-array-copy`,
  `f2py-callback`,
  `f2py-meson-build`,
  `f2py-quick-wrap`,
  `f2py-signature-intent`
- `old-fortran-programming-idioms`: `legacy-alternate-return`,
  `legacy-assigned-goto`
- `openmp-6.0.1-fortran-examples`: `openmp-atomic-capture-fortran`,
  `openmp-collapse-fortran`,
  `openmp-fixed-form-sentinel`,
  `openmp-target-map-fortran`,
  `openmp-task-depend-fortran`
- `openmpi-5.0.10-fortran-reference`: `openmpi-allreduce`,
  `openmpi-cartesian-shift`,
  `openmpi-derived-struct`,
  `openmpi-f08-hello`,
  `openmpi-f08-ring`,
  `openmpi-file-view`,
  `openmpi-legacy-mpifh`,
  `openmpi-legacy-use-mpi`,
  `openmpi-nonblocking-send`,
  `openmpi-rma-flush`,
  `openmpi-source-filter`
- `prima-modernization-case-study`: `legacy-differential-testing`,
  `legacy-incremental-migration`
- `stdlib-0.8.1-docs`: `stdlib-dynamic-text`,
  `stdlib-hashmap`,
  `stdlib-linear-system`,
  `stdlib-normal-random`,
  `stdlib-quadrature`,
  `stdlib-source-filter`,
  `stdlib-string-number`,
  `stdlib-string-type`

## Decision

The header and table reflect the current corpus; the source-specific paragraphs below
record measurements taken when each source was added.

Keep all 25 sources in the first core. Every source owns at least one matching benchmark answer,
and most own several. Small sources such as the floating-point guide and PRIMA case study deliver a
unique pass for negligible byte cost. The two largest installed-index contributors, gfortran and
stdlib, also supply broad unique coverage.

`llvm-flang-23.1.8-docs` was added to close a compiler-specific gap: `compiler="flang"` previously
returned only untagged general docs. Its 19 stored Markdown files were narrowed to 14 chunked files
(200 chunks, 213681 core bytes) by excluding five measured-noise or duplicate documents:
`OpenMPSupport.md` tagged generic OpenMP queries with a repeated feature-status table containing
internal test paths, `Intrinsics.md` duplicated the Fortran-lang intrinsics reference,
`AssumedRank.md` is a compiler-internals design note, `OptionComparison.md` is a large
cross-compiler option table that outranked the gfortran manual on gfortran-specific queries, and
`FortranFeatureHistory.md` is a general history cheat sheet with no Flang-specific value.
`F202X.md` was also measured and rejected: it added 24 chunks and a small top-rank cost without
fixing the Fortran 2023 overview case. The narrowed source has no pass-level regressions on the
134 pre-existing cases and flips three previously failing lexical cases to pass (two
source-neutral, plus `cmake-fortran-modules` via a ranking shift); on still-passing lexical
cases it moves one rank better and three worse, and all seven Flang-specific cases pass on all
three providers. Unfiltered generic queries will occasionally surface Flang passages, so the
server's compiler-qualification guidance and `compiler` filter remain the guard for
compiler-specific questions.

`lfortran-0.71.0-docs` closes the equivalent gap for `compiler="lfortran"`. Six Markdown files are
ingested from the commit pinned by lightweight tag v0.71.0 (78ac7d0); the auto-generated
`progress.md` status table (38 chunks of test filenames under a stale 0.12.0 banner) is retained
in ingestion but excluded from chunking, leaving five chunked files, 68 chunks, and 73666
compressed core bytes. The initial draft's `language.md` (generic Fortran advocacy that ranked
first on `fpm-create-project`), `index.md` (stale 2019 roadmap and hidden toctree blocks), and
`array_of_special_types.md` (LLVM descriptor layout internals) were dropped, `installation.md`
was measured and rejected (+48 chunks and a rank-one lexical hit on `negative-netcdf-filters`
for one conda-install question), and `doc/man/lfortran.md` was added for compiler flags missing
from `usage.md`. All twelve LFortran-specific cases pass on lexical (ranks 1-2) and hybrid
(ranks 1-3), and eleven of twelve pass on semantic (the bare `-fdefault-real-8` exact-flag query
passes lexical and hybrid at rank 1 but is outside the semantic top ten). LFortran owns twelve
unique lexical passes and has zero pass regressions and zero recovered passes on the 141
pre-existing cases on every provider, with hybrid negative accuracy still 10/10. Pre-existing
hit@1 on positive cases is identical to the 24-source corpus on all three providers; pre-existing
MRR moves from 0.787944 to 0.787689 on lexical (one still-passing case to a worse rank), from
0.663398 to 0.662020 on semantic (two worse), and improves from 0.702439 to 0.703075 on hybrid
(one better). LFortran appears in the lexical top ten of 8/141 pre-existing cases (0.65% of slots
versus 1.11% of chunks) and takes no lexical or hybrid rank-one position. On semantic it appears
in the top ten of 32/141 pre-existing cases (2.77% of slots), including rank 1 on the
already-failing semantic negative case `negative-nvfortran-memory` from man-page boilerplate;
unfiltered hybrid queries still abstain on it. The thirteenth case, `lfortran-filter-general-docs`,
verifies that `compiler="lfortran"` still returns untagged general documentation. Citations use
commit-pinned GitHub blob URLs rather than a moving HTML docs site.

The first run placed `language-coarray-teams` just outside the lexical top ten and recovered it after
several unrelated omissions. Removing gfortran's generated, link-only keyword index eliminated 114
redundant chunks and moved the actual `GET_TEAM` explanation to rank seven without a regression.
This is a general boilerplate-ranking improvement, not query-specific boosting. The report also
shows that source-neutral cases can be lost through corpus-wide ranking interaction; therefore
`unique_passes` is a more defensible content-attribution measure than raw losses alone.

The 2026-08-22 re-measure lowered the rendered chunk-size cap from 4,000 to 1,600 characters.
Lexical retrieval traded two marginal passes (`language-coarray-teams`, `cmake-fortran-modules`) and
1.6 points of hit@1; semantic and hybrid retrieval improved materially because chunks no longer
exceed the embedding model's 512-token budget, and the hybrid abstention threshold was reswept from
0.785 to 0.79 to restore negative-query accuracy under the new score distribution.

The 2026-12-26 chunking change splits oversized code fences at inner blank lines with balanced
language fences while reserving wrapper characters in the 1,600-character rendered budget, keeps
fences non-nested under CommonMark rules with exact source line ranges, and treats literal-include
directives as indivisible spans so all 12 registered literal includes stay expanded in chunks.
Corpus chunk count drops from 6,143 to 6,118, with zero chunks over 1,600 characters and zero
chunks ending inside an open CommonMark fence. Measured against commit 9b1b7ed, lexical passes 140
to 139 (losing `cmake-fortran-modules` from lexical rank 10 to rank 12 behind re-chunked NumPy and
Fortran-lang CMake tutorial passages; hit@1 rises 0.724 to 0.731 and MRR moves 0.8013 to 0.7998).
Semantic passes 128 to 130 with zero pass losses, gaining `fypp-template-loop` (rank 1) and
`legacy-unformatted-io-compatibility` (rank 2), and improves hit@10 from 0.883 to 0.897 and MRR
from 0.673 to 0.676 while positive hit@1 moves 0.579 to 0.572. Hybrid passes 133 to 132:
`language-submodules-dependency` moves below the calibrated 0.79 semantic abstention gate (hybrid
returns no results while lexical ranks it first and semantic still passes it at rank 5), leaving
hybrid hit@10 at 0.841 and negative accuracy at 1.00. Lowering `semantic_threshold` to 0.785 in a
cached sweep would recover positive passes but drop hybrid negative accuracy from 1.00 to 0.90, so
the calibrated threshold stays 0.79.
