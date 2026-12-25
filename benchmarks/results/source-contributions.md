# Source contribution report

Measured 2026-12-25 against the 141-case lexical suite, including seven LLVM Flang questions and
the rendered chunk-size cap of 1,600 characters with expansion-aware literal-include sizing and
fence-preserving splits. The complete 24-source corpus contains 6,077 chunks, produces a
12,955,648-byte installed lexical index and a 3,913,124-byte compressed core bundle, and passes
126 cases. Baseline hit@10 is 0.962, MRR is 0.788,
and mean local query latency was 7.82 ms.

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
| `beliavsky-fortran-packages-list` | 90 | 117290 | 274432 | 8 | 8 | 0 | 3 | 0 | 7.857 |
| `cmake-4.4.0-fortran-docs` | 117 | 86413 | 241664 | 6 | 6 | 0 | 2 | 1 | 7.759 |
| `codee-open-catalog-fortran-subset` | 43 | 35014 | 94208 | 5 | 5 | 0 | 0 | 1 | 7.172 |
| `fortitude-0.9.2-reference` | 488 | 196359 | 647168 | 8 | 8 | 0 | 3 | 5 | 7.279 |
| `fortran-lang-best-practices` | 42 | 46569 | 106496 | 1 | 1 | 0 | 2 | 0 | 7.834 |
| `fortran-lang-build-and-link-guide` | 59 | 82935 | 196608 | 1 | 1 | 0 | 1 | 2 | 7.848 |
| `fortran-lang-floating-point-guide` | 6 | 2968 | 8192 | 1 | 1 | 0 | 0 | 0 | 7.829 |
| `fortran-lang-fortran-95-reference` | 87 | 82441 | 208896 | 1 | 1 | 0 | 2 | 1 | 7.596 |
| `fortran-lang-intrinsics-reference` | 533 | 497742 | 1556480 | 3 | 3 | 0 | 4 | 5 | 6.676 |
| `fortran-lang-object-oriented-programming` | 63 | 78509 | 204800 | 1 | 1 | 0 | 2 | 2 | 7.450 |
| `fortran-lang-package-index-additions` | 34 | 45462 | 106496 | 7 | 7 | 0 | 2 | 4 | 7.680 |
| `fortran-lang-python-rosetta-stone` | 29 | 34264 | 73728 | 1 | 1 | 0 | 0 | 1 | 9.043 |
| `fortran-lang-quickstart` | 51 | 52651 | 135168 | 1 | 1 | 0 | 2 | 1 | 7.279 |
| `fpm-0.13.0-docs` | 252 | 164871 | 450560 | 8 | 8 | 0 | 2 | 1 | 7.149 |
| `fypp-3.2-manual` | 75 | 68386 | 176128 | 5 | 5 | 0 | 1 | 1 | 7.722 |
| `gfortran-16.2.0-manual` | 817 | 720744 | 2252800 | 8 | 9 | 0 | 7 | 7 | 6.777 |
| `gnu-make-4.4.1-build-reference` | 64 | 77697 | 212992 | 5 | 5 | 0 | 1 | 1 | 7.815 |
| `llvm-flang-23.1.8-docs` | 200 | 212402 | 491520 | 9 | 10 | 0 | 1 | 3 | 7.152 |
| `numpy-2.5.2-f2py-docs` | 149 | 156082 | 397312 | 5 | 5 | 0 | 2 | 2 | 7.109 |
| `old-fortran-programming-idioms` | 88 | 111416 | 282624 | 2 | 2 | 0 | 1 | 5 | 7.147 |
| `openmp-6.0.1-fortran-examples` | 571 | 555109 | 1691648 | 5 | 5 | 0 | 4 | 6 | 8.060 |
| `openmpi-5.0.10-fortran-reference` | 362 | 191528 | 704512 | 10 | 10 | 0 | 4 | 0 | 7.522 |
| `prima-modernization-case-study` | 3 | 2567 | 4096 | 2 | 2 | 0 | 1 | 0 | 7.514 |
| `stdlib-0.8.1-docs` | 1854 | 602859 | 2338816 | 8 | 8 | 0 | 9 | 8 | 6.053 |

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
- `fortran-lang-quickstart`: `fortran-lang-do-concurrent`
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

Keep all 24 sources in the first core. Every source owns at least one matching benchmark answer,
and most own several. Small sources such as the floating-point guide and PRIMA case study deliver a
unique pass for negligible byte cost. The two largest installed-index contributors, gfortran and
stdlib, also supply broad unique coverage.

`llvm-flang-23.1.8-docs` was added to close a compiler-specific gap: `compiler="flang"` previously
returned only untagged general docs. Its 19 stored Markdown files were narrowed to 14 chunked files
(200 chunks, 212402 core bytes) by excluding five measured-noise or duplicate documents:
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
