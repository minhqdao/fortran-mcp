"""Tests for hybrid rank fusion."""

import pytest
from pydantic import HttpUrl

from fortran_mcp.hybrid import HybridSearchProvider
from fortran_mcp.search import SearchError, SearchResult
from fortran_mcp.sources import DocumentType, SourceAuthority


def _result(chunk_id: str) -> SearchResult:
    return SearchResult(
        chunk_id=chunk_id * 32,
        score=1,
        source_id="source",
        source_title="Source",
        document_type=DocumentType.ECOSYSTEM_GUIDE,
        authority=SourceAuthority.OFFICIAL,
        topics=("test",),
        compilers=("gfortran",),
        fortran_versions=("Fortran 2018",),
        version="1",
        revision="v1",
        path=f"{chunk_id}.md",
        headings=(chunk_id,),
        line_start=1,
        line_end=2,
        text=chunk_id,
        url=HttpUrl(f"https://example.com/{chunk_id}"),
    )


class FakeProvider:
    def __init__(self, results: tuple[SearchResult, ...]) -> None:
        self.results = results
        self.call: tuple[str, int, str | None, str | None, str | None, str | None] | None = None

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
        self.call = (query, limit, source_id, compiler, source_version, fortran_version)
        return self.results[:limit]

    def get_chunk(self, chunk_id: str) -> SearchResult:
        return next(result for result in self.results if result.chunk_id == chunk_id)


def test_hybrid_rejects_invalid_threshold() -> None:
    with pytest.raises(ValueError, match="threshold"):
        HybridSearchProvider(FakeProvider(()), FakeProvider(()), semantic_threshold=1.1)


@pytest.mark.parametrize("limit", [0, 21])
def test_hybrid_rejects_out_of_range_limits_before_searching(limit: int) -> None:
    lexical = FakeProvider(())
    semantic = FakeProvider(())
    provider = HybridSearchProvider(lexical, semantic)

    with pytest.raises(SearchError, match="limit must be between 1 and 20"):
        provider.search("question", limit=limit, authority="official")

    assert lexical.call is None
    assert semantic.call is None


def test_hybrid_fusion_rewards_results_found_by_both_providers() -> None:
    shared = _result("a")
    lexical = FakeProvider((_result("b"), shared))
    semantic = FakeProvider((_result("c"), shared))
    provider = HybridSearchProvider(lexical, semantic)

    results = provider.search(
        "question",
        limit=2,
        source_id="source",
        compiler="gfortran",
        source_version="1",
        fortran_version="Fortran 2018",
    )

    assert [result.chunk_id for result in results] == [shared.chunk_id, _result("b").chunk_id]
    assert results[0].score > results[1].score
    assert (
        lexical.call
        == semantic.call
        == (
            "question",
            10,
            "source",
            "gfortran",
            "1",
            "Fortran 2018",
        )
    )


def test_hybrid_get_chunk_uses_lexical_source_of_truth() -> None:
    expected = _result("a")
    provider = HybridSearchProvider(FakeProvider((expected,)), FakeProvider(()))

    assert provider.get_chunk(expected.chunk_id) == expected


def test_hybrid_abstains_below_threshold_unless_source_is_explicit() -> None:
    # The rankers disagree on the top result, so a below-threshold score is the only evidence.
    provider = HybridSearchProvider(
        FakeProvider((_result("a").model_copy(update={"score": 0.785}),)),
        FakeProvider((_result("b").model_copy(update={"score": 0.785}),)),
    )

    assert not provider.search("unsupported")
    assert not provider.search("unsupported", authority="official")
    assert provider.search("question", source_id="source")


def test_hybrid_returns_results_above_the_reviewed_threshold() -> None:
    provider = HybridSearchProvider(
        FakeProvider((_result("a").model_copy(update={"score": 0.795}),)),
        FakeProvider((_result("b").model_copy(update={"score": 0.795}),)),
    )

    assert provider.search("covered")


def test_hybrid_trusts_agreeing_top_results_below_threshold() -> None:
    # Lexical and semantic search independently rank the same passage first at 0.78.
    shared = _result("a").model_copy(update={"score": 0.78})
    provider = HybridSearchProvider(
        FakeProvider((shared, _result("b"))),
        FakeProvider((shared, _result("c").model_copy(update={"score": 0.70}))),
    )

    results = provider.search("covered by agreement")

    assert results[0].chunk_id == shared.chunk_id
    assert {result.chunk_id for result in results} == {
        shared.chunk_id,
        _result("b").chunk_id,
        _result("c").chunk_id,
    }


def test_hybrid_still_abstains_when_only_the_top_three_agree() -> None:
    # A shared top-three result with different rank-one passages admits negative queries.
    lexical = (_result("a").model_copy(update={"score": 0.78}), _result("b"))
    semantic = (
        _result("c").model_copy(update={"score": 0.78}),
        _result("a").model_copy(update={"score": 0.77}),
    )
    provider = HybridSearchProvider(FakeProvider(lexical), FakeProvider(semantic))

    assert provider.search("domain-adjacent") == ()


def test_hybrid_accepts_explicit_dialect_with_lexical_evidence() -> None:
    result = _result("a").model_copy(
        update={"score": 0.75, "source_id": "openmp-6.0.1-fortran-examples"}
    )
    # The semantic ranker disagrees on the top result, so only dialect evidence can apply.
    provider = HybridSearchProvider(
        FakeProvider((result,)),
        FakeProvider((_result("b").model_copy(update={"score": 0.75}),)),
    )

    assert provider.search("OpenMP task dependency")


def test_hybrid_accepts_concentrated_document_evidence() -> None:
    results = tuple(
        _result(str(index)).model_copy(
            update={"score": 0.75, "source_id": "same", "path": "same.md"}
        )
        for index in range(8)
    )
    # The lexical ranker disagrees on the top result, so only concentration can apply the source.
    provider = HybridSearchProvider(FakeProvider(results[::-1]), FakeProvider(results))

    assert provider.search("coherent low scoring answer")


def test_hybrid_concentrated_boundary_matches_calibrated_counts() -> None:
    # The fake provider sees 10 semantic results: four from one file (40%) pass; three (30%)
    # fail the four-result concentration minimum even though 30% clears the 25% ratio.
    concentrated = tuple(
        _result(str(index)).model_copy(
            update={"score": 0.75, "source_id": "same", "path": "same.md"}
        )
        for index in range(4)
    )
    spread = tuple(
        _result(f"other-{index}").model_copy(
            update={"score": 0.60, "source_id": f"other-{index}", "path": f"other-{index}.md"}
        )
        for index in range(12)
    )
    # Reversed lexical order keeps rank-one agreement out of the decision.
    passing = HybridSearchProvider(
        FakeProvider(spread + concentrated), FakeProvider(concentrated + spread)
    )
    assert passing.search("coherent topic")

    sparse = tuple(
        _result(str(index)).model_copy(
            update={"score": 0.75, "source_id": "same", "path": "same.md"}
        )
        for index in range(3)
    )
    more_spread = tuple(
        _result(f"other-{index}").model_copy(
            update={"score": 0.60, "source_id": f"other-{index}", "path": f"other-{index}.md"}
        )
        for index in range(13)
    )
    failing = HybridSearchProvider(
        FakeProvider(more_spread + sparse), FakeProvider(sparse + more_spread)
    )
    assert failing.search("sparse topic") == ()


def test_hybrid_limits_results_from_one_document() -> None:
    repeated = tuple(
        _result(str(index)).model_copy(update={"source_id": "same", "path": "same.md"})
        for index in range(4)
    )
    different = _result("f").model_copy(update={"source_id": "other", "path": "other.md"})
    provider = HybridSearchProvider(
        FakeProvider((*repeated, different)), FakeProvider((*repeated, different))
    )

    results = provider.search("covered", limit=5)

    assert len(results) == 5
    assert sum(result.path == "same.md" for result in results) == 4
    assert results[-1] == different.model_copy(update={"score": results[-1].score})


def test_hybrid_backfills_when_few_documents_match() -> None:
    repeated = tuple(
        _result(str(index)).model_copy(update={"source_id": "same", "path": "same.md"})
        for index in range(5)
    )
    provider = HybridSearchProvider(FakeProvider(repeated), FakeProvider(repeated))

    assert len(provider.search("covered", limit=5)) == 5
