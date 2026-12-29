"""Tests for local lexical documentation search."""

import json
from pathlib import Path

import pytest

from fortran_mcp.documents import DocumentChunk
from fortran_mcp.search import SearchError, _fts_queries, build_index, get_chunk, search


def _chunk(
    chunk_id: str,
    *,
    headings: tuple[str, ...],
    text: str,
    path: str = "pages/spec/manifest.md",
    source_id: str = "fpm-0.13.0-docs",
    revision: str = "5097350c24ea7b5ceec233714f5a2604f79d0c02",
) -> DocumentChunk:
    return DocumentChunk(
        id=chunk_id,
        source_id=source_id,
        revision=revision,
        path=path,
        headings=headings,
        line_start=10,
        line_end=20,
        text=text,
        sha256="a" * 64,
    )


def _index(tmp_path: Path) -> Path:
    chunks = [
        _chunk(
            "1" * 32,
            headings=("Manifest reference", "OpenMP"),
            text="Add OpenMP as a built-in metapackage dependency in fpm.toml.",
        ),
        _chunk(
            "2" * 32,
            headings=("Installation",),
            text="Install the Fortran Package Manager using pipx.",
            path="pages/install/index.md",
        ),
        _chunk(
            "3" * 32,
            headings=("The `stdlib_sorting` module", "`sort`"),
            text="Sort an input array using the stdlib sort procedure.",
            path="manual/specs/stdlib_sorting.md",
            source_id="stdlib-0.8.1-docs",
            revision="v0.8.1",
        ),
        _chunk(
            "4" * 32,
            headings=("Options controlling Fortran dialect",),
            text="Use -std=f2018 to request conformance warnings for Fortran 2018.",
            path="manual/Fortran-Dialect-Options.md",
            source_id="gfortran-16.2.0-manual",
            revision="gcc-16.2.0",
        ),
        _chunk(
            "5" * 32,
            headings=("TEAM_NUMBER",),
            text="The TEAM_NUMBER intrinsic returns the team number of a coarray.",
            path="manual/TEAM_NUMBER.md",
            source_id="fortran-lang-intrinsics-reference",
            revision="36d35714a4bc4e7d77183ecdfe09ed7107f3fff2",
        ),
    ]
    chunk_dir = tmp_path / "chunks"
    chunk_dir.mkdir()
    (chunk_dir / "fpm-0.13.0-docs.jsonl").write_text(
        "".join(json.dumps(chunk.model_dump(mode="json")) + "\n" for chunk in chunks),
        encoding="utf-8",
    )
    index_path = tmp_path / "search.db"
    assert build_index(tmp_path, index_path) == 5
    return index_path


def test_search_returns_ranked_passage_with_citation(tmp_path: Path) -> None:
    results = search("use openmp dependency", index_path=_index(tmp_path))

    assert results[0].chunk_id == "1" * 32
    assert results[0].headings == ("Manifest reference", "OpenMP")
    assert str(results[0].url) == "https://fpm.fortran-lang.org/spec/manifest.html"
    assert results[0].line_start == 10


def test_natural_language_prefers_all_meaningful_terms(tmp_path: Path) -> None:
    results = search("How do I use OpenMP as a dependency?", index_path=_index(tmp_path))

    assert results[0].chunk_id == "1" * 32
    assert results[0].score > 0


def test_recommendation_phrasing_is_not_used_as_a_search_term() -> None:
    strict, fallback = _fts_queries(
        "Why should modern Fortran prefer allocatable arrays over pointer arrays?"
    )

    assert (
        strict == '"modern" AND "fortran" AND "allocatable" AND "arrays" AND "over" AND "pointer"'
    )
    assert "why" not in fallback
    assert "should" not in fallback
    assert "prefer" not in fallback


def test_search_matches_inflected_words(tmp_path: Path) -> None:
    results = search("dependencies", index_path=_index(tmp_path))

    assert results[0].chunk_id == "1" * 32


@pytest.mark.parametrize(
    "query",
    ["Order array values from smallest to largest", "Array values sorted from smallest to largest"],
)
def test_sort_direction_is_matched_as_a_phrase(tmp_path: Path, query: str) -> None:
    chunks = tmp_path / "chunks"
    chunks.mkdir()
    docs = (
        _chunk(
            "1" * 32,
            headings=("Find the k-th smallest value",),
            text="Find the smallest array value.",
        ),
        _chunk(
            "2" * 32,
            headings=("Sort an input array",),
            text="Order array values in increasing order.",
        ),
    )
    (chunks / "search.jsonl").write_text("".join(doc.model_dump_json() + "\n" for doc in docs))
    index = tmp_path / "search.db"
    build_index(tmp_path, index)

    results = search(query, limit=1, index_path=index)
    assert results[0].chunk_id == docs[1].id
    results = search("Find the k-th smallest array value", limit=1, index_path=index)
    assert results[0].chunk_id == docs[0].id
    assert _fts_queries("Sort from the Highest to the Lowest")[0] == '"sort" AND "decreasing"'
    assert _fts_queries("Arranging from highest to lowest")[0] == '"arranging" AND "decreasing"'
    assert '"smallest"' in _fts_queries("Range from smallest to largest integer")[0]


def test_search_fills_results_with_partial_matches(tmp_path: Path) -> None:
    results = search("OpenMP dependency installation", limit=3, index_path=_index(tmp_path))

    assert [result.chunk_id for result in results] == ["1" * 32, "2" * 32]


def test_search_can_filter_by_source(tmp_path: Path) -> None:
    index_path = _index(tmp_path)
    assert not search("OpenMP", source_id="missing-source", index_path=index_path)

    results = search("sort array", source_id="stdlib-0.8.1-docs", index_path=index_path)
    assert [result.source_id for result in results] == ["stdlib-0.8.1-docs"]
    assert str(results[0].url) == (
        "https://github.com/fortran-lang/stdlib/blob/v0.8.1/doc/specs/stdlib_sorting.md"
    )

    compiler_results = search(
        "f2018 conformance",
        source_id="gfortran-16.2.0-manual",
        index_path=index_path,
    )
    assert str(compiler_results[0].url) == (
        "https://gcc.gnu.org/onlinedocs/gcc-16.2.0/gfortran/Fortran-Dialect-Options.html"
    )


def test_search_filters_compiler_and_source_version(tmp_path: Path) -> None:
    index_path = _index(tmp_path)

    results = search(
        "f2018 conformance",
        compiler="GFORTRAN",
        source_version="16.2.0",
        index_path=index_path,
    )

    assert [result.source_id for result in results] == ["gfortran-16.2.0-manual"]
    assert results[0].compilers == ("gfortran",)
    assert results[0].fortran_versions == ()

    # An untagged source is not specific to a compiler or standard, so a filter
    # must not starve it.
    for general in (
        search("OpenMP dependency", compiler="gfortran", index_path=index_path),
        search("OpenMP dependency", compiler="ifx", index_path=index_path),
        search("OpenMP dependency", fortran_version="Fortran 2018", index_path=index_path),
        search("OpenMP dependency", fortran_version="2018", index_path=index_path),
    ):
        assert general[0].source_id == "fpm-0.13.0-docs"

    # A source tagged for a standard matches canonical names and year shorthands.
    for fortran_version in ("Fortran 2018", "fortran 2018", "2018", "F2018"):
        assert search("team number", fortran_version=fortran_version, index_path=index_path)
    assert not search("team number", fortran_version="Fortran 2023", index_path=index_path)
    assert not search("team number", fortran_version="2023", index_path=index_path)

    # A source version family matches ("16.2" for "16.2.0"), an unrelated one does not.
    family = search("f2018 conformance", source_version="16.2", index_path=index_path)
    assert family[0].source_id == "gfortran-16.2.0-manual"
    assert not search("f2018 conformance", source_version="15.2.0", index_path=index_path)
    assert not search("f2018", compiler="gfortran", source_version="15.2.0", index_path=index_path)


def test_get_chunk_returns_an_exact_passage(tmp_path: Path) -> None:
    result = get_chunk("2" * 32, index_path=_index(tmp_path))

    assert result.headings == ("Installation",)
    assert str(result.url) == "https://fpm.fortran-lang.org/install/"


def test_get_chunk_rejects_unknown_or_invalid_ids(tmp_path: Path) -> None:
    index_path = _index(tmp_path)

    with pytest.raises(SearchError, match="32 lowercase hexadecimal"):
        get_chunk("invalid", index_path=index_path)
    with pytest.raises(SearchError, match="chunk not found"):
        get_chunk("f" * 32, index_path=index_path)


@pytest.mark.parametrize(("query", "limit"), [("", 5), ("OpenMP", 0), ("OpenMP", 21)])
def test_search_rejects_invalid_input(tmp_path: Path, query: str, limit: int) -> None:
    with pytest.raises(SearchError):
        search(query, limit=limit, index_path=_index(tmp_path))


def test_index_rejects_stale_chunks(tmp_path: Path) -> None:
    chunk = _chunk("3" * 32, headings=("Old",), text="Old docs").model_copy(
        update={"revision": "old"}
    )
    chunk_dir = tmp_path / "chunks"
    chunk_dir.mkdir()
    (chunk_dir / "stale.jsonl").write_text(chunk.model_dump_json() + "\n", encoding="utf-8")

    with pytest.raises(SearchError, match="stale chunks"):
        build_index(tmp_path, tmp_path / "search.db")


def test_missing_core_data_has_actionable_install_command(tmp_path: Path) -> None:
    with pytest.raises(SearchError, match=r"fortran-mcp data install core"):
        search("modules", index_path=tmp_path / "missing.db")
