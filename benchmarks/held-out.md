# Held-out retrieval at five results

Use the [reviewed suite](retrieval.toml) to develop changes. Run the separate
[held-out suite](held-out.toml) after choosing a candidate; don't tune against
these cases. It uses the MCP default of five results and doesn't pin a source.

```bash
uv run fortran-mcp-benchmark --suite benchmarks/held-out.toml \
  --index data/fortran-mcp-core.db --limit 5
```

Compare hit@1, hit@5, and negative accuracy. The JSON also emits hit@10, but
that isn't a top-ten measurement at `--limit 5`. A negative passes only if
the provider returns no passages.

Body terms screen candidates, not answers. Review the five returned passages
and record the rank of the first one that supports the answer below. Use
`top_chunk_ids` and `read_fortran_chunk` on the same index to check the passage
and its citation. A passage about a different compiler or one that merely lists
an option or API does not count. Record term-matcher and human scores separately
if they disagree. This is a citation-support check, not a live link audit.

## Lexical baseline

Measured on the local 4,743-passage core matching data release `2026.12.1`, at
`392a0cc` before stdlib status or ranking changes. Automatic and reviewed scores
agree: **3/8 at rank one, 5/8 in the top five, 0/3 abstentions**. All 55 returned
IDs resolve to local passages with registry-consistent URLs and revisions. No
compiler-scoped result was tagged for a different compiler.

| Case (omit `heldout-`) | Evidence required | First supporting rank and citation |
| --- | --- | --- |
| `stable-sort` | A stable procedure or permutation that preserves ties; not just any sorting routine. | Miss; [stdlib has stable sort guidance](https://github.com/fortran-lang/stdlib/blob/v0.8.1/doc/specs/stdlib_sorting.md). |
| `sort-permutation` | Return the sorting indices and explain that they can reorder related data. | 1, [stdlib sorting](https://github.com/fortran-lang/stdlib/blob/v0.8.1/doc/specs/stdlib_sorting.md). |
| `allocate-mold` | Use `MOLD=` for the dynamic type without the value copy of `SOURCE=`. | 1, [Fortran-lang polymorphism guide](https://fortran-lang.org/learn/oop_features_in_fortran/object_oriented_programming_techniques/). |
| `fpm-local-dependency` | Declare a dependency with `path` relative to the manifest, not a registry setting or `source-dir`. | Miss; [fpm has a local dependencies section](https://fpm.fortran-lang.org/spec/manifest.html#local-dependencies). |
| `mpi-waitall-statuses` | Pass `MPI_STATUSES_IGNORE` as `array_of_statuses` to `MPI_Waitall`. | 2, [Open MPI `MPI_Waitall`](https://docs.open-mpi.org/en/v5.0.10/man-openmpi/man3/MPI_Waitall.3.html). |
| `cmake-probe-flag` | Use `check_fortran_compiler_flag` and identify its result variable; acceptance doesn't prove the flag has the intended effect. | 3, [CMake flag check](https://cmake.org/cmake/help/v4.4/module/CheckFortranCompilerFlag.html). |
| `gfortran-bounds` | Explain that gfortran's `-fcheck=bounds` enables subscript checks without enabling all checks. | 1, [gfortran code generation options](https://gcc.gnu.org/onlinedocs/gcc-16.2.0/gfortran/Code-Gen-Options.html). |
| `flang-fixed-form` | Explain that LLVM Flang's `-ffixed-form` overrides the filename convention. | Miss; the indexed Flang driver passage names the flag but doesn't explain the override. |
| `ifx-generic-flag` | Abstain; generic loop advice and options for other compilers don't answer the ifx report question. | Returned 5; the compiler filter excluded wrong-compiler sources that appeared unfiltered, but general passages remained. |
| `hdf5-collective` | Abstain; linking HDF5 is not evidence for configuring collective writes. | Returned 5; fpm's HDF5 metapackage page was first. |
| `sundials-rootfinding` | Abstain; generic Fortran callbacks are not evidence for the SUNDIALS Fortran API. | Returned 5; a package list's root-finding category was first. |
