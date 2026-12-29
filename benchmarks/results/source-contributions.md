# Source contribution report

Measured 2026-12-29 against the 190-case lexical suite, including sixteen LLVM Flang, sixteen
Fortitude, and twelve LFortran-specific questions plus one `compiler="lfortran"` filter canary,
23 stdlib cases, and 18 source-neutral ecosystem discovery questions.
Chunks use a 1,600-character rendered cap, expansion-aware literal-include sizing, fence-balanced
oversized-fence splits, and lead-in-aware cuts that keep a short introducing paragraph with its
following quotation, list, or table. The 25-source corpus contains 4,750 chunks, a
12,492,800-byte installed index, and a 3,934,551-byte
compressed core bundle, and passes 176 cases. Baseline hit@10 is 0.978,
MRR is 0.824, and mean local query latency is 6.70 ms.

The reproducible command is:

```bash
uv run fortran-mcp-contributions --data-dir data \
  --output benchmarks/results/source-contributions.json
```

The JSON report is checked in and regenerated with the command above: it includes all case IDs and
exact floating-point timings. This reviewed summary records the decisions and measurements, and its
table rows and unique-case lists are checked against the JSON by `tests/test_contribution.py`.

`Core bytes` is the deterministic compressed core-bundle reduction when the source and its license
notice are omitted. `Index bytes` is the installed SQLite reduction. One semantic vector is stored
per chunk. `Open` counts source-neutral cases lost on omission whose matching baseline passage came
from that source. `Pinned` counts such cases that name `expected_source`; only that source can
answer them, so they are unique by construction. Only open cases show whether another source could
answer instead. `Lost` also includes indirect cutoff/ranking losses. `Recovered` counts previously
failing cases that pass without the source. Rank changes count cases that still pass but move within
the top ten. Latency is the mean with that source omitted and is machine-specific.

| Source | Chunks/vectors | Core bytes | Index bytes | Open | Pinned | Lost | Recovered | Rank worse | Rank better | Omitted ms |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| `beliavsky-fortran-packages-list` | 91 | 117493 | 270336 | 4 | 0 | 4 | 0 | 0 | 2 | 6.574 |
| `cmake-4.4.0-fortran-docs` | 117 | 85651 | 233472 | 0 | 6 | 6 | 0 | 1 | 2 | 6.657 |
| `codee-open-catalog-fortran-subset` | 43 | 33525 | 90112 | 0 | 5 | 5 | 0 | 0 | 1 | 7.015 |
| `fortitude-0.9.2-reference` | 207 | 163151 | 462848 | 1 | 16 | 17 | 0 | 4 | 5 | 6.566 |
| `fortran-lang-best-practices` | 42 | 49707 | 114688 | 0 | 1 | 1 | 0 | 0 | 0 | 6.787 |
| `fortran-lang-build-and-link-guide` | 60 | 79626 | 200704 | 0 | 1 | 1 | 0 | 2 | 2 | 6.776 |
| `fortran-lang-floating-point-guide` | 6 | 5451 | 8192 | 0 | 1 | 1 | 0 | 0 | 0 | 6.767 |
| `fortran-lang-fortran-95-reference` | 86 | 83536 | 196608 | 0 | 1 | 1 | 0 | 0 | 0 | 6.675 |
| `fortran-lang-intrinsics-reference` | 528 | 499230 | 1540096 | 0 | 3 | 3 | 0 | 3 | 6 | 6.045 |
| `fortran-lang-object-oriented-programming` | 63 | 80305 | 196608 | 1 | 1 | 2 | 0 | 1 | 0 | 6.662 |
| `fortran-lang-package-index-additions` | 35 | 45452 | 106496 | 6 | 0 | 6 | 0 | 1 | 1 | 6.690 |
| `fortran-lang-python-rosetta-stone` | 28 | 32162 | 77824 | 0 | 1 | 1 | 0 | 0 | 0 | 7.383 |
| `fortran-lang-quickstart` | 51 | 53027 | 131072 | 0 | 2 | 2 | 0 | 0 | 1 | 7.197 |
| `fpm-0.13.0-docs` | 250 | 164624 | 434176 | 0 | 8 | 11 | 0 | 3 | 3 | 6.519 |
| `fypp-3.2-manual` | 72 | 71038 | 167936 | 0 | 5 | 5 | 0 | 0 | 1 | 6.647 |
| `gfortran-16.2.0-manual` | 818 | 728817 | 2265088 | 4 | 7 | 12 | 0 | 4 | 9 | 5.791 |
| `gnu-make-4.4.1-build-reference` | 64 | 83160 | 204800 | 0 | 5 | 5 | 0 | 0 | 3 | 6.645 |
| `lfortran-0.71.0-docs` | 68 | 76690 | 167936 | 0 | 12 | 12 | 0 | 0 | 2 | 6.804 |
| `llvm-flang-23.1.8-docs` | 188 | 202025 | 479232 | 0 | 16 | 17 | 0 | 0 | 4 | 6.648 |
| `numpy-2.5.2-f2py-docs` | 148 | 157809 | 393216 | 0 | 5 | 5 | 0 | 1 | 1 | 6.559 |
| `old-fortran-programming-idioms` | 89 | 110084 | 274432 | 2 | 0 | 2 | 0 | 0 | 5 | 6.613 |
| `openmp-6.0.1-fortran-examples` | 551 | 555682 | 1662976 | 0 | 5 | 6 | 0 | 3 | 5 | 5.990 |
| `openmpi-5.0.10-fortran-reference` | 362 | 191178 | 700416 | 0 | 11 | 12 | 0 | 3 | 2 | 6.367 |
| `prima-modernization-case-study` | 3 | 2966 | 8192 | 2 | 0 | 2 | 0 | 0 | 0 | 6.943 |
| `stdlib-0.8.1-docs` | 780 | 599340 | 1933312 | 0 | 23 | 23 | 0 | 4 | 5 | 5.869 |

## Unique cases

- `beliavsky-fortran-packages-list`: `ecosystem-gnuplot-plotting`,
  `ecosystem-image-io`,
  `ecosystem-matplotlib-plotting`,
  `ecosystem-toml-parser`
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
  `fortitude-common-block-rule`,
  `fortitude-config-discovery`,
  `fortitude-double-precision`,
  `fortitude-implicit-external`,
  `fortitude-include-statement`,
  `fortitude-invalid-tab`,
  `fortitude-magic-number-array-size`,
  `fortitude-missing-intent`,
  `fortitude-mpi-module`,
  `fortitude-old-array-literal`,
  `fortitude-preprocessor-files`,
  `fortitude-rule-index-message`,
  `fortitude-star-kind`,
  `fortitude-target-standard`,
  `fortitude-trailing-backslash`,
  `legacy-common-block-module`
- `fortran-lang-best-practices`: `fortran-lang-allocatable-practice`
- `fortran-lang-build-and-link-guide`: `fortran-lang-link-objects`
- `fortran-lang-floating-point-guide`: `fortran-lang-floating-tolerance`
- `fortran-lang-fortran-95-reference`: `fortran-lang-assumed-shape`
- `fortran-lang-intrinsics-reference`: `fortran-lang-intrinsic-c-pointer`,
  `fortran-lang-intrinsics-source-filter`,
  `fortran-lang-move-alloc`
- `fortran-lang-object-oriented-programming`: `fortran-lang-type-extension`,
  `language-generic-distinguishability`
- `fortran-lang-package-index-additions`: `ecosystem-automatic-differentiation-tool`,
  `ecosystem-design-patterns`,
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
  `language-coarray-change-team`,
  `language-coarray-events`,
  `language-coarray-form-team`,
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
  `flang-unsupported-extensions`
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
  `stdlib-sort-array`,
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
stdlib, also supply broad unique coverage. Read `Open` as the evidence that survives competition:
seven sources carry all twenty open unique passes; for the other eighteen, every unique pass comes
from a pinned case, which suits a library's own reference but leaves replaceability untested there.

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

The 2026-12-29 refresh restored 368 `Status: Experimental` labels and added seven stdlib chunks.
Lexical hit@5 and hit@10 were unchanged; `stdlib-bitsets-bit-count` and `stdlib-hash-fnv1a`
moved from rank 1 to 2. The incremental build reused 4,364 vectors and embedded 386 new stdlib
passages. Semantic lost no passes. Hybrid lost `stdlib-quadrature` (rank 1 to no results) and
still abstained on all ten reviewed negatives. No search thresholds were changed.

Normalizing sort directions recovered `stdlib-sort-array` at rank 1 in lexical search and moved it
from rank 6 to 1 in hybrid. No other reviewed ranks changed; the semantic report reproduced
unchanged. Changing the global heading weight lost passes.

Of the four remaining lexical misses, fixed-to-free conversion has evidence spread across the
source-form guide and PRIMA. Fortran 2023 enumeration and `TYPEOF` need explanations beyond compiler
status tables; assigned `FORMAT` needs a migration example; characterization baselines need guidance
on capturing and comparing pre-change outputs. No new sources or weaker expectations were added.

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

`fortitude-0.9.2-reference` was reworked on 2026-12-27 after a review found that every citation
returned 404 and that 56% of its chunks were fragments. The published Read the Docs site uses MkDocs
directory URLs while the registry appended `.html` to all 111 citations (verified live:
`rules/assumed-size.html` returns 404 and `rules/assumed-size/` returns 200), so citations now use
`citation_format = "source"` against the commit-pinned upstream `docs/` directory. A deterministic
`fortitude-rules` converter emits `manual/` pages: the five guide pages are copied verbatim, each
rule page keeps its single `# name (CODE)` title while its section headings become inline labels so
the rule chunks as one passage (the ten rules over 1,600 characters split in two), and the rule index
replaces its status-icon spans with status words and promotes the category tables to H2. Upstream
bytes stay in the ingestion record, and a clean-room re-ingest reproduced the archive checksum and
all 111 upstream files. Fortitude chunks drop from 491 to 207 (rule pages 387 to 115, index 25 to
13), chunks under 200 characters from 277 to 12 (all in the untouched guides), and compressed core
bytes from 202703 to 163878; the corpus falls from 5,026 to 4,742 chunks and the installed index from
12,652,544 to 12,468,224 bytes. All eight pre-existing Fortitude cases were location-only; the
seven retained cases now carry body-verified terms, and `fortitude-fixed-form` was a false pass
because the FAQ never mentions fixed-form source, so it was replaced by
`fortitude-preprocessor-files`. `fortitude-common-block` now targets the rule-index row, and nine
cases were added across rule pages and the index. Measured
against the exact baseline at commit 4c45cd2: on the 170 pre-existing non-Fortitude cases, lexical
and semantic show zero pass changes (five and three single-rank moves), while hybrid loses
`legacy-entry-procedure`, whose Fortitude passage ranks first on both lexical and semantic but whose
top semantic score fell from 0.7958 to 0.7815, below the 0.79 abstention gate; a threshold sweep
showed 0.78 would recover it and two other cases but drop negative accuracy to 0.90
(`negative-openacc-deep-copy` sits at 0.7861), so the gate stays. Lexical passes rise 163 to 171
(hit@1 0.726 to 0.744, MRR 0.8060 to 0.8172), semantic 155 to 164 (hit@1 0.625 to 0.631, MRR 0.7237
to 0.7270), and hybrid 161 to 169 (hit@1 0.696 to 0.705, MRR 0.7695 to 0.7752) with negative accuracy
1.00. Fortitude owns 16 unique lexical passes, up from 8. The loss came from the hybrid gate
ignoring lexical evidence that agreed with a below-threshold semantic top score; the gate change
recorded below recovers it.

The hybrid abstention gate was changed on 2026-12-27 after the Fortitude rework exposed it. For an
unfiltered question, the gate returned nothing whenever the top semantic score was below 0.79, even
when lexical search ranked that same passage first. Lexical and semantic search ranking the same
passage first now establishes applicability, as an explicit source filter, a named dialect, or
concentrated document evidence already did; no threshold changed. Measured on the same indexes, hybrid
passes 169 to 172, gaining `legacy-entry-procedure` (top semantic score 0.7815),
`stdlib-string-number` (0.7521), and `legacy-equivalence-replacement` (0.6932), each at rank one on
the passage both rankers put first, with no losses, no other rank changes, and negative accuracy
1.00; hit@1 rises 0.705 to 0.722, hit@10 0.903 to 0.920, and MRR 0.7752 to 0.7923. Agreement carries
no separate score floor, so its safety rests on two different rankers independently choosing the same
passage; none of the ten negative queries has agreeing rank-one results. A looser rule accepting
agreement anywhere in the top three was measured and rejected: it adds six more passes
(`cmake-fortran-preprocess-source`, `language-submodules-dependency`, `legacy-assigned-goto`,
`legacy-hollerith-character`, `legacy-dec-structure-derived-type`, and
`legacy-differential-testing`) but answers `negative-cuda-memory`, `negative-hdf5-hyperslab`, and
`negative-mkl-scalapack`, dropping negative accuracy to 0.70. The narrower variant requiring one
ranker's top hit inside the other's top three adds four passes and answers the same three negative
queries, so no top-three relaxation is safe. `language-submodules-dependency` remains a hybrid gap
because its lexical and semantic top passages differ.

The benchmark scorer was tightened on 2026-12-27 after a review found passes resting on navigation
text. Expected terms and term groups must now appear in the passage body, because text inherited
from ancestor headings is context rather than an answer, and an expected heading must match whole
words; `heading = "Io"` had matched every package-index chunk through its `Additional ...` title.
Re-scoring the checked-in results first showed that no pass depends on either relaxation: passes
stay at 171 lexical, 164 semantic, and 172 hybrid, and only three rank entries move, each off a
passage that carried a term in a heading alone. Lexically `language-submodules-dependency` moves
from a constructor listing under the inherited heading "Completing the dependency inversion" to the
submodule explanation (rank 1 to 2) and `language-coarray-events` from rank 1 to 4; on hybrid
`language-coarray-events` moves from 1 to 2. Lexical hit@1 moves 0.744 to 0.733 and MRR 0.8172 to
0.8101, hybrid hit@1 0.722 to 0.716 and MRR 0.7923 to 0.7894. Unique passes are unchanged for every
source, and three rank cells move by one (Fortitude worse 2 to 3, object-oriented programming worse
3 to 2, gfortran better 10 to 11). `language-coarray-events` still passes on passages that only
list function names, a weakness in its expectation rather than in the scorer.

Five expectations were tightened on 2026-12-27 after a review showed loose terms letting weaker
passages pass. `legacy-common-block-module` required only "common" and "module", so semantic search
passed on f2py's page about wrapping COMMON blocks for Python; it now also requires a word marking
the feature obsolete and passes on Fortitude's COMMON-block rule on all three providers.
`language-coarray-events` passed on link lists once headings stopped counting; it now requires the
event variable and passes on gfortran's event notes. `legacy-incremental-migration` required the
bare word "test" plus one smallness word; it now also requires "moderniz" or "refactor". Two
language cases the Flang note had already called loose were retargeted.
`language-generic-distinguishability` now requires "resolution", which excludes Flang's passage
calling the rules inadequate and lands on Fortran-lang's statement that polymorphic arguments
related by inheritance cannot be distinguished. `language-coarray-teams` now requires creation or
activation wording, which excludes Flang's Fortran 2018 status table and lands on gfortran's team
notes; no single passage explains both operations, so the case accepts either. Lexical
passes stay 171 with hit@1 0.733 to 0.750 and MRR 0.8101 to 0.8210; semantic passes
move 164 to 163 (hit@1 0.631 to 0.619, MRR 0.7270 to 0.7195) because the distinguishability answer
was then outside its top ten; hybrid passes stay 172 with hit@1 0.716 to 0.722 and MRR 0.7894 to 0.7924.
Unique lexical passes move to the sources that answer the questions: Flang 18 to 16, gfortran 8 to
10, Fortitude 16 to 17, and Fortran-lang object-oriented programming 1 to 2; the other 21 sources
are unchanged. A more direct statement of the distinguishability rule exists in the same source
(`performance_and_ease_of_use/index.md`, quote at lines 321-329). Its "Restrictions on generic
declarations" lead-in sat at the end of the previous chunk, leaving the quote without the words
"generic" or "interface". Lead-in-aware cuts now keep that paragraph with the quote: its chunk
appears at positions 10, 2, and 4 in the lexical, semantic, and hybrid `top_chunk_ids` lists for
`language-generic-distinguishability` (it was absent from all three before). Case passes are
unchanged, with the hybrid case's passing rank moving from 5 to 6. The chunker moves 55 lead-in
paragraphs across 12 sources, changing 64 existing chunk-end boundaries and adding one chunk
(4,742 to 4,743), without losing any nonblank source line. Paragraphs that continue the preceding
list item, contain list or fence lines, or precede a numbered section title stay in place. Lexical
hit rates are unchanged, with one
still-passing case moving from rank 7 to 8; semantic hit@1 rises 0.622 to 0.633 and hybrid hit@1
0.728 to 0.733, both from rank changes on still-passing cases.

The ecosystem questions were made source-neutral on 2026-12-27 after a review showed that both
package lists' unique passes were circular. All 15 cases had pinned their own list, an exact package
name found only there, and a category heading, so each list was unique for all of its cases by
construction, and `heading = "Io"` had matched every package-index chunk through its
`Additional ...` title. Each question now accepts every package the corpus lists for the need and
names no source. Three questions about needs only Beliavsky's list covers (Gnuplot plotting, TOML
parsing, image files) were added because the earlier questions under-represented it, and the JSON
and formatter questions were reworded to stop naming or describing a single package. Package names
that are also ordinary words or identifiers are qualified by repository, for example
`nicholaswogan/Differentia` and `urbanjost/M_time`. Measured on the 190-case suite, lexical passes
move 171 to 175 of 180 positive cases (hit@1 0.750 to 0.756, MRR 0.8210 to 0.8240), semantic 163 to
170 (hit@10 0.9261 to 0.9444, MRR 0.7195 to 0.7251), and hybrid 172 to 176 (hit@10 0.9205 to
0.9222, MRR 0.7924 to 0.8026, negative accuracy 1.00). The lists' unique lexical passes fall from 8
and 7 to Beliavsky 4 (matplotlib pyplot, Gnuplot, TOML, image files) and package-index 6 (YAML,
Parquet, PyTorch, the formatter, Tapenade, design patterns). The other eight needs (JSON,
command-line arguments, automatic differentiation, date and time, ODE solvers, SQLite, unit testing,
netCDF) are answered by either list or by fpm's own documentation, so neither list is unique for
them. Semantic now passes the JSON (rank 1), command-line (rank 4), formatter (rank 5), and
image-file (rank 4) questions; on hybrid the JSON question moves from rank 6 to 2, the command-line
question from 7 to 2, and the formatter question from 5 to 1, while the new image-file question
lands at rank 2. The coarray team question was split into FORM TEAM and CHANGE TEAM because no
passage explains both; both pass on all three providers, and gfortran is unique for each (10 unique
passes after the earlier tightening, 11 with the split).

The `Unique` column was split into `Open` and `Pinned` on 2026-12-27 so that the by-construction
part of the count is visible for every source. The JSON report gains `open_unique_passes`; no
retrieval measurement changed. Of the 154 unique lexical passes, 134 are cases that name
`expected_source` and 20 are source-neutral. The twenty sit in seven sources: package-index
additions 6, gfortran 4, Beliavsky 4, the old idioms 2, the PRIMA case study 2, Fortitude 1, and
object-oriented programming 1. The other eighteen sources answer no source-neutral question alone.
That is expected for a library's own reference, where questions are naturally about that library,
but it means the suite does not test whether another source could replace them; open questions are
worth adding where sources overlap, as the ecosystem, language, and migration questions already do.
