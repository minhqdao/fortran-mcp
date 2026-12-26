# Source contribution report

Measured 2026-12-27 against the 178-case lexical suite, including sixteen LLVM Flang and twelve
LFortran-specific questions plus one `compiler="lfortran"` filter canary, and 23 stdlib cases.
Chunks use a 1,600-character rendered cap, expansion-aware literal-include sizing, and fence-balanced
oversized-fence splits. The 25-source corpus contains 5,026 chunks, a
12,652,544-byte installed index, and a 3,968,224-byte
compressed core bundle, and passes 163 cases. Baseline hit@10 is 0.970,
MRR is 0.806, and mean local query latency is 7.65 ms.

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
| `beliavsky-fortran-packages-list` | 91 | 117118 | 278528 | 8 | 8 | 0 | 0 | 2 | 7.420 |
| `cmake-4.4.0-fortran-docs` | 117 | 83636 | 233472 | 6 | 6 | 0 | 0 | 3 | 7.269 |
| `codee-open-catalog-fortran-subset` | 43 | 35677 | 98304 | 5 | 5 | 0 | 0 | 1 | 7.307 |
| `fortitude-0.9.2-reference` | 491 | 202703 | 651264 | 8 | 8 | 0 | 2 | 9 | 7.100 |
| `fortran-lang-best-practices` | 42 | 49107 | 118784 | 1 | 1 | 0 | 0 | 1 | 7.626 |
| `fortran-lang-build-and-link-guide` | 60 | 83130 | 204800 | 1 | 1 | 0 | 2 | 3 | 7.315 |
| `fortran-lang-floating-point-guide` | 6 | 4260 | 12288 | 1 | 1 | 0 | 0 | 0 | 7.339 |
| `fortran-lang-fortran-95-reference` | 86 | 82894 | 208896 | 1 | 1 | 0 | 1 | 3 | 7.219 |
| `fortran-lang-intrinsics-reference` | 528 | 497386 | 1536000 | 3 | 3 | 0 | 4 | 7 | 6.662 |
| `fortran-lang-object-oriented-programming` | 63 | 77434 | 204800 | 1 | 1 | 0 | 3 | 3 | 7.388 |
| `fortran-lang-package-index-additions` | 35 | 47314 | 106496 | 7 | 7 | 0 | 2 | 5 | 7.213 |
| `fortran-lang-python-rosetta-stone` | 28 | 32120 | 81920 | 1 | 1 | 0 | 0 | 2 | 7.341 |
| `fortran-lang-quickstart` | 51 | 53758 | 135168 | 2 | 2 | 0 | 0 | 1 | 7.254 |
| `fpm-0.13.0-docs` | 250 | 158019 | 442368 | 8 | 9 | 0 | 2 | 2 | 7.074 |
| `fypp-3.2-manual` | 72 | 72743 | 176128 | 5 | 5 | 0 | 0 | 4 | 7.574 |
| `gfortran-16.2.0-manual` | 817 | 732953 | 2256896 | 8 | 9 | 0 | 2 | 11 | 6.481 |
| `gnu-make-4.4.1-build-reference` | 64 | 82484 | 217088 | 5 | 5 | 0 | 0 | 3 | 7.629 |
| `lfortran-0.71.0-docs` | 68 | 80973 | 176128 | 12 | 12 | 0 | 0 | 2 | 7.221 |
| `llvm-flang-23.1.8-docs` | 188 | 203741 | 487424 | 18 | 18 | 0 | 1 | 4 | 7.541 |
| `numpy-2.5.2-f2py-docs` | 148 | 154874 | 389120 | 5 | 5 | 0 | 2 | 2 | 7.173 |
| `old-fortran-programming-idioms` | 89 | 112613 | 282624 | 2 | 2 | 0 | 0 | 5 | 7.281 |
| `openmp-6.0.1-fortran-examples` | 551 | 560558 | 1671168 | 5 | 5 | 0 | 2 | 8 | 6.670 |
| `openmpi-5.0.10-fortran-reference` | 362 | 193788 | 704512 | 11 | 11 | 0 | 3 | 2 | 6.969 |
| `prima-modernization-case-study` | 3 | 6213 | 12288 | 2 | 2 | 0 | 0 | 0 | 7.293 |
| `stdlib-0.8.1-docs` | 773 | 599508 | 1908736 | 22 | 22 | 0 | 3 | 11 | 6.690 |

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
  `cmake-fortran-modules`,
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
- `llvm-flang-23.1.8-docs`: `flang-do-concurrent-restrictions`,
  `flang-drivers`,
  `flang-executable-stack`,
  `flang-extensions-default`,
  `flang-fortran-2023-status`,
  `flang-gfortran-options`,
  `flang-gpu-offload-runtime`,
  `flang-ignore-tkr`,
  `flang-openmp-atomic-extensions`,
  `flang-preprocessing`,
  `flang-preprocessor-literals`,
  `flang-real16-libquadmath`,
  `flang-standard-violations`,
  `flang-standards-support`,
  `flang-unsigned-type`,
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
- `stdlib-0.8.1-docs`: `stdlib-ascii-to-lower`,
  `stdlib-bitsets-bit-count`,
  `stdlib-bitsets-from-string`,
  `stdlib-dynamic-text`,
  `stdlib-hash-fnv1a`,
  `stdlib-hashmap`,
  `stdlib-io-get-line`,
  `stdlib-io-loadtxt`,
  `stdlib-linear-system`,
  `stdlib-logger-add-unit`,
  `stdlib-normal-random`,
  `stdlib-optval-default`,
  `stdlib-quadrature`,
  `stdlib-source-filter`,
  `stdlib-str2num-stream`,
  `stdlib-string-number`,
  `stdlib-string-type`,
  `stdlib-stringlist-insert-at`,
  `stdlib-strings-replace-all`,
  `stdlib-strings-starts-with`,
  `stdlib-system-run`,
  `stdlib-system-runtime-os`

## Decision

The header and table reflect the current corpus; the source-specific paragraphs below
record measurements taken when each source was added or reworked.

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

`stdlib-0.8.1-docs` was reworked on 2026-12-26 from native chunking (`converter = "none"` over
`doc/**`) to a deterministic `stdlib-specs` converter emitting 38 specification documents from
`doc/specs/` into `manual/specs/` (`published_path_prefix = "manual"` mapping back to the same
tag-pinned `doc/specs/*.md` GitHub URLs). The 332 `{!example/...!}` directives targeting UTF-8
files are expanded inline from 324 real example files; the 1 directive targeting
MacRoman-encoded `example_svd.f90` gets an explicit comment because ingestion requires UTF-8.
Demoting procedure field labels to bold text, dropping Experimental status stubs and Performance
benchmarks timing tables, and omitting empty container headings keep each procedure's description,
syntax, arguments, and example coherent. stdlib chunks drop from 1853 to 773 (chunks under 200
characters fall from 1085 to 96, median length rises from 137 to 896 characters), total corpus
chunks drop from 6,118 to 5,038, and the installed lexical index shrinks from 13,094,912 to
12,664,832 bytes (stdlib marginal index bytes 2,334,720 to 1,904,640). Measured on an exact HEAD
baseline run over the expanded 169-case suite (14 new cases on previously untested modules, suite
grown from 155 to 169 cases), lexical passes 145 to 154 (14 new cases 6 to 14, existing stdlib 8/9
to 8/9, non-stdlib 131 to 132 with 0 lost and +1 gained `cmake-fortran-modules`), semantic passes
136 to 146 (14 new 6 to 14, existing stdlib 8/9 to 9/9, non-stdlib 0 lost and +1 gained, hit@10
0.855 to 0.918, MRR 0.642 to 0.705), and hybrid passes 137 to 152 (14 new 5 to 14, existing stdlib
7/9 to 8/9 gaining `stdlib-sort-array`, non-stdlib 125 to 130 with 0 lost and 5 gained, hit@10
0.799 to 0.893, MRR 0.678 to 0.748, negative accuracy 1.00). Longer coherent procedure chunks
lowered semantic top-score distributions relative to the old tiny fragments, so only the hybrid
concentrated-evidence bounds were reswept (`CONCENTRATED_DOCUMENT_RESULTS` 8 to 4 and
`CONCENTRATED_DOCUMENT_RATIO` 0.70 to 0.25, leaving both cosine thresholds at 0.79 and 0.74 on a
flat plateau), which keeps 10/10 negative abstention and recovers five pre-existing non-stdlib
passes. stdlib now owns 22 unique lexical passes (up from 8) and every source still owns at least
one. The sole remaining existing-case gap is lexical `stdlib-sort-array`: the query's literal word
"smallest" favors `selection` chunks on keyword search, while semantic and hybrid both retrieve
`sort`.

`llvm-flang-23.1.8-docs` was re-measured on 2026-12-27 after a review found false passes in its
benchmark expectations. Two more stored files were excluded from chunking: `index.md` is a toctree
navigation page and `ReleaseNotes.md` is an unrendered template with literal `{{version}}` tokens
and five empty sections, which together contributed 12 chunks, matched no benchmark answer, and
surfaced in the lexical top ten of four cases. The exclusion alone moves no pass and ranks
`fortran-lang-allocatable-practice` one better. Seven Flang cases were tightened to body-verified
terms: the opposite questions about extensions accepted by default and extensions deliberately not
supported both passed on the same tail fragment of the not-supported list on all three providers,
because that H3 section inherits its parent H2 heading and the term `flang` was satisfied by the H1
alone; four cases matched passages whose body never says "flang", `flang-drivers` used the file's
H1 as its expected heading, which matched all 35 of its chunks, and `flang-gfortran-options` took its
only term from its own heading. The two extension questions now
resolve to disjoint passages. Nine cases were added to cover the eight chunked documents that had
no dedicated question (`Directives.md`, `DoConcurrent.md`, `Preprocessing.md`, `Unsigned.md`,
`FAQ.md`, `GettingStarted.md`, `OpenMP-extensions.md`, and `Real16MathSupport.md`) plus the
Fortran 2023 status table, so every chunked Flang document except `Overview.md` has one. All
sixteen Flang-specific cases pass on all three
providers, and the 163 untouched cases show zero pass changes on every provider (hybrid moves
`fortran-lang-allocatable-practice` one better and `ecosystem-source-formatter` one worse). Lexical
passes rise 154 to 163 (hit@1 0.711 to 0.726, MRR 0.7953 to 0.8060), semantic 146 to 155 (hit@1 0.604
to 0.625, MRR 0.7046 to 0.7237), and hybrid 152 to 161 (hit@1 0.667 to 0.696, MRR 0.7478 to 0.7695)
with negative accuracy unchanged at 1.00. Flang's 18 unique lexical passes are its sixteen specific
cases plus the same two source-neutral cases as before; those two match a Fortran 2018 status-table
row and a passage calling the standard's generic-distinguishability rules inadequate, so they
reflect loose expectations in the language cases rather than Flang's content value.
