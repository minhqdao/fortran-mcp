"""Tests for retrieval benchmark metrics."""

import json
from pathlib import Path

import pytest

from fortran_mcp.benchmark import BenchmarkCase, BenchmarkSuite, load_suite, main, run_benchmark
from fortran_mcp.search import SearchResult


class FakeProvider:
    def __init__(self, results: dict[str, tuple[SearchResult, ...]]) -> None:
        self.results = results

    def search(
        self,
        query: str,
        *,
        limit: int = 5,
        source_id: str | None = None,
        compiler: str | None = None,
        source_version: str | None = None,
        fortran_version: str | None = None,
        document_type: str | None = None,
        authority: str | None = None,
        topic: str | None = None,
    ) -> tuple[SearchResult, ...]:
        return self.results.get(query, ())[:limit]

    def get_chunk(self, chunk_id: str) -> SearchResult:
        raise NotImplementedError


def _result(path: str, *, text: str = "Text") -> SearchResult:
    return SearchResult.model_validate(
        {
            "chunk_id": "a" * 32,
            "score": 1,
            "source_id": "source",
            "source_title": "Source",
            "document_type": "ecosystem-guide",
            "authority": "official",
            "topics": ["test"],
            "version": "1",
            "revision": "v1",
            "path": path,
            "headings": ["Heading"],
            "line_start": 1,
            "line_end": 2,
            "text": text,
            "url": "https://example.com",
        }
    )


def test_benchmark_calculates_positive_and_negative_metrics() -> None:
    suite = BenchmarkSuite(
        schema_version=1,
        cases=(
            BenchmarkCase(
                id="positive",
                category="exact",
                query="found",
                expected_source="source",
                expected_path="expected.md",
            ),
            BenchmarkCase(
                id="negative",
                category="negative",
                query="absent",
                expect_no_results=True,
            ),
        ),
    )
    provider = FakeProvider({"found": (_result("other.md"), _result("expected.md"))})

    report = run_benchmark(suite, provider)

    assert report.hit_at_1 == 0
    assert report.hit_at_3 == 1
    assert report.mean_reciprocal_rank == 0.5
    assert report.negative_accuracy == 1
    assert all(result.passed for result in report.results)


def test_benchmark_can_match_source_neutral_content_terms() -> None:
    suite = BenchmarkSuite(
        schema_version=1,
        cases=(
            BenchmarkCase(
                id="migration-guidance",
                category="migration",
                query="modernize safely",
                expected_term_groups=(
                    ("characterization tests", "baseline tests"),
                    ("small changes", "incremental changes"),
                ),
            ),
        ),
    )
    provider = FakeProvider(
        {
            "modernize safely": (
                _result("unrelated.md", text="Use characterization tests before small changes."),
            )
        }
    )

    report = run_benchmark(suite, provider)

    assert report.hit_at_1 == 1
    assert report.categories["migration"].pass_rate == 1


def test_benchmark_matches_terms_in_passage_bodies_not_inherited_headings() -> None:
    suite = BenchmarkSuite(
        schema_version=1,
        cases=(
            BenchmarkCase(
                id="submodules",
                category="paraphrase",
                query="submodules",
                expected_terms=("submodule",),
                expected_term_groups=(("dependency", "recompilation"),),
            ),
        ),
    )
    listing = _result("listing.md", text="end submodule").model_copy(
        update={"headings": ("Completing the dependency inversion",)}
    )
    explanation = _result("cycles.md", text="Submodules break dependency cycles.")
    provider = FakeProvider({"submodules": (listing, explanation)})

    report = run_benchmark(suite, provider)

    assert report.results[0].rank == 2


def test_benchmark_matches_expected_heading_as_whole_words() -> None:
    suite = BenchmarkSuite(
        schema_version=1,
        cases=(
            BenchmarkCase(
                id="parquet",
                category="paraphrase",
                query="parquet",
                expected_terms=("parquet-fortran",),
                expected_heading="Io",
            ),
        ),
    )
    other_category = _result("more.md", text="parquet-fortran").model_copy(
        update={"headings": ("Additional entries",)}
    )
    io_category = _result("io.md", text="parquet-fortran").model_copy(
        update={"headings": ("Additional entries", "Io")}
    )
    provider = FakeProvider({"parquet": (other_category, io_category)})

    report = run_benchmark(suite, provider)

    assert report.results[0].rank == 2


def test_benchmark_matches_multiword_terms_across_line_wraps() -> None:
    suite = BenchmarkSuite(
        schema_version=1,
        cases=(
            BenchmarkCase(
                id="distinguish",
                category="paraphrase",
                query="distinguish",
                expected_terms=("specific procedure",),
                expected_term_groups=(("compile-time resolution",),),
            ),
        ),
    )
    wrapped = _result(
        "wrapped.md",
        text="a specific\nprocedure for compile-time\nresolution",
    )
    provider = FakeProvider({"distinguish": (wrapped,)})

    report = run_benchmark(suite, provider)

    assert report.results[0].rank == 1


def test_reviewed_benchmark_suite_is_valid() -> None:
    suite = load_suite(Path(__file__).parents[1] / "benchmarks" / "retrieval.toml")

    assert len(suite.cases) == 190
    assert {case.category for case in suite.cases} == {
        "exact",
        "filter",
        "migration",
        "negative",
        "paraphrase",
    }
    new_cases = [case for case in suite.cases if case.id.startswith("language-")]
    assert len(new_cases) == 12
    assert {case.answer_authority for case in new_cases} == {"guidance", "normative"}
    ecosystem_cases = [case for case in suite.cases if case.id.startswith("ecosystem-")]
    assert len(ecosystem_cases) == 18
    # Discovery questions accept any valid package, so no list is chosen in advance.
    assert not any(case.expected_source or case.expected_heading for case in ecosystem_cases)
    assert all(case.expected_term_groups for case in ecosystem_cases)
    # The contribution report counts a case as pinned only when it names its source, so a filter
    # without one would be misclassified as open.
    assert all(
        case.expected_source is not None
        for case in suite.cases
        if (
            case.source_filter
            or case.compiler_filter
            or case.source_version_filter
            or case.fortran_version_filter
        )
    )


def test_held_out_suite_is_separate_and_source_neutral() -> None:
    benchmarks = Path(__file__).parents[1] / "benchmarks"
    reviewed = load_suite(benchmarks / "retrieval.toml")
    held_out = load_suite(benchmarks / "held-out.toml")

    assert {case.id for case in held_out.cases}.isdisjoint(case.id for case in reviewed.cases)
    assert {case.query.casefold() for case in held_out.cases}.isdisjoint(
        case.query.casefold() for case in reviewed.cases
    )
    assert all(
        case.source_filter is None and case.expected_source is None for case in held_out.cases
    )
    assert any(case.compiler_filter and not case.expect_no_results for case in held_out.cases)
    assert any(case.expect_no_results for case in held_out.cases)


def test_benchmark_cli_uses_requested_cutoff(
    monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    suite = BenchmarkSuite(
        schema_version=1,
        cases=(
            BenchmarkCase(
                id="case", category="paraphrase", query="query", expected_terms=("answer",)
            ),
        ),
    )
    distractor = _result("other.md")
    provider = FakeProvider({"query": (*(distractor,) * 5, _result("answer.md", text="answer"))})
    monkeypatch.setattr("fortran_mcp.benchmark.load_suite", lambda _path: suite)
    monkeypatch.setattr("fortran_mcp.benchmark.SQLiteSearchProvider", lambda _index: provider)

    main(["--limit", "5"])
    top_five = json.loads(capsys.readouterr().out)
    assert top_five["limit"] == 5
    assert top_five["results"][0]["returned"] == 5
    assert not top_five["results"][0]["passed"]

    main([])
    default = json.loads(capsys.readouterr().out)
    assert default["limit"] == 10
    assert default["results"][0]["rank"] == 6


@pytest.mark.parametrize("limit", ["0", "21"])
def test_benchmark_cli_rejects_out_of_range_limits(
    limit: str, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    monkeypatch.setattr(
        "fortran_mcp.benchmark.SQLiteSearchProvider", lambda _index: pytest.fail("provider created")
    )

    with pytest.raises(SystemExit) as error:
        main(["--limit", limit])

    assert error.value.code == 2
    assert "--limit must be between 1 and 20" in capsys.readouterr().err


def test_checked_in_benchmark_reports_match_reviewed_suite() -> None:
    root = Path(__file__).parents[1]
    suite = load_suite(root / "benchmarks" / "retrieval.toml")
    expected_ids = {case.id for case in suite.cases}

    for filename in (
        "sqlite-fts5.json",
        "semantic-bge-small-en-v1.5.json",
        "hybrid-bge-small-en-v1.5.json",
    ):
        report = json.loads(
            (root / "benchmarks" / "results" / filename).read_text(encoding="utf-8")
        )
        assert report["cases"] == len(suite.cases)
        assert len(report["results"]) == len(suite.cases)
        assert {result["id"] for result in report["results"]} == expected_ids
