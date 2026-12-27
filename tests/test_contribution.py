"""Tests for leave-one-source-out contribution metrics."""

import json
from pathlib import Path

from fortran_mcp.benchmark import BenchmarkReport, CaseResult
from fortran_mcp.contribution import _compare_reports, _unique_passes

RESULTS_DIR = Path(__file__).parents[1] / "benchmarks" / "results"


def _report(results: tuple[CaseResult, ...]) -> BenchmarkReport:
    return BenchmarkReport(
        provider="test",
        cases=len(results),
        hit_at_1=0,
        hit_at_3=0,
        hit_at_5=0,
        hit_at_10=0,
        mean_reciprocal_rank=0,
        negative_accuracy=0,
        mean_latency_ms=0,
        categories={},
        results=results,
    )


def _case(case_id: str, *, passed: bool, rank: int | None) -> CaseResult:
    return CaseResult(
        id=case_id,
        category="paraphrase",
        query=case_id,
        answer_authority="guidance",
        passed=passed,
        rank=rank,
        latency_ms=1,
        returned=1,
        top_chunk_ids=(),
    )


def test_compare_reports_separates_unique_passes_interference_and_rank_changes() -> None:
    baseline = _report(
        (
            _case("unique", passed=True, rank=1),
            _case("interference", passed=False, rank=None),
            _case("worse", passed=True, rank=1),
            _case("better", passed=True, rank=3),
        )
    )
    omitted = _report(
        (
            _case("unique", passed=False, rank=None),
            _case("interference", passed=True, rank=2),
            _case("worse", passed=True, rank=4),
            _case("better", passed=True, rank=1),
        )
    )

    assert _compare_reports(baseline, omitted) == (
        ("unique",),
        ("interference",),
        1,
        1,
    )


def test_unique_passes_separate_source_neutral_cases_from_pinned_ones() -> None:
    winning_sources = {"open": "source", "pinned": "source", "elsewhere": "other"}

    # Only cases this source answered count, and only the source-neutral ones are open.
    assert _unique_passes(("open", "pinned", "elsewhere"), winning_sources, "source", {"open"}) == (
        ("open", "pinned"),
        ("open",),
    )
    assert _unique_passes((), winning_sources, "source", {"open"}) == ((), ())


def test_reviewed_contribution_summary_matches_json() -> None:
    data = json.loads((RESULTS_DIR / "source-contributions.json").read_text(encoding="utf-8"))
    lines = (RESULTS_DIR / "source-contributions.md").read_text(encoding="utf-8").splitlines()

    for source in data["sources"]:
        open_unique = len(source["open_unique_passes"])
        pinned_unique = len(source["unique_passes"]) - open_unique
        assert set(source["open_unique_passes"]) <= set(source["unique_passes"])
        row = (
            f"| `{source['source_id']}` | {source['chunks']} | {source['compressed_core_bytes']} | "
            f"{source['installed_index_bytes']} | {open_unique} | {pinned_unique} | "
            f"{len(source['passes_lost_without_source'])} | "
            f"{len(source['recovered_passes_without_source'])} | "
            f"{source['rank_regressions_without_source']} | "
            f"{source['rank_improvements_without_source']} | "
            f"{source['mean_latency_ms_without_source']:.3f} |"
        )
        assert row in lines, f"summary table row mismatch for {source['source_id']}"

    expected_bullets = "\n".join(
        f"- `{source['source_id']}`: "
        + ",\n  ".join(f"`{case}`" for case in source["unique_passes"])
        for source in sorted(data["sources"], key=lambda item: item["source_id"])
        if source["unique_passes"]
    )
    unique_section = (
        "\n".join(lines).split("## Unique cases\n\n", 1)[1].split("\n\n## Decision", 1)[0]
    )
    assert unique_section == expected_bullets

    baseline = data["baseline"]
    summary_text = "\n".join(lines)
    assert f"contains {data['chunks']:,} chunks" in summary_text
    assert f"{data['installed_index_bytes']:,}-byte" in summary_text
    assert f"{data['compressed_core_bytes']:,}-byte" in summary_text
    assert f"passes {baseline['passed']} cases" in summary_text
