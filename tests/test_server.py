"""Smoke tests for the MCP server."""

import asyncio
from collections.abc import Iterable
from pathlib import Path
from typing import Any, cast

import pytest
from mcp.types import CallToolResult
from pydantic import HttpUrl

from fortran_mcp.hybrid import HybridSearchProvider
from fortran_mcp.provision import ProvisionResult
from fortran_mcp.search import SearchProvider, SearchResult, SQLiteSearchProvider, build_index
from fortran_mcp.semantic import SemanticSearchProvider, build_semantic_index
from fortran_mcp.server import mcp, serve_http, serve_stdio
from fortran_mcp.sources import DocumentType, SourceAuthority

from .test_search import _chunk
from .test_semantic import FakeEmbeddingModel


def test_server_has_expected_name() -> None:
    assert mcp.name == "Fortran MCP"
    assert "Cite each result's URL" in str(mcp.instructions)
    assert "coverage gap" in str(mcp.instructions)
    assert "name that compiler or standard" in str(mcp.instructions)


def test_server_exposes_documentation_search() -> None:
    tools = asyncio.run(mcp.list_tools())

    assert [tool.name for tool in tools] == ["search_fortran_docs", "read_fortran_chunk"]


def test_server_exposes_source_and_chunk_resources() -> None:
    resources = asyncio.run(mcp.list_resources())
    templates = asyncio.run(mcp.list_resource_templates())

    assert [str(resource.uri) for resource in resources] == ["fortran-docs://sources"]
    assert {str(template.uri_template) for template in templates} == {
        "fortran-docs://chunks/{chunk_id}",
        "fortran-docs://sources/{source_id}",
    }


def test_sources_resource_contains_registered_version() -> None:
    contents = asyncio.run(mcp.read_resource("fortran-docs://sources"))
    items = list(cast("Iterable[Any]", contents))

    assert '"version": "0.13.0"' in items[0].content


def test_search_tool_uses_provider_contract(monkeypatch: Any) -> None:
    expected = SearchResult(
        chunk_id="a" * 32,
        score=1.0,
        source_id="test-source",
        source_title="Test source",
        document_type=DocumentType.ECOSYSTEM_GUIDE,
        authority=SourceAuthority.COMMUNITY,
        topics=("test",),
        version="1",
        revision="v1",
        path="guide.md",
        headings=("Guide",),
        line_start=1,
        line_end=2,
        text="Result",
        url=HttpUrl("https://example.com/guide"),
    )

    class FakeProvider:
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
            assert (query, limit, source_id, compiler, source_version, fortran_version) == (
                "query",
                3,
                "test-source",
                None,
                None,
                None,
            )
            return (expected,)

        def get_chunk(self, chunk_id: str) -> SearchResult:
            assert chunk_id == expected.chunk_id
            return expected

    monkeypatch.setattr("fortran_mcp.server.search_provider", FakeProvider)
    searched = asyncio.run(
        mcp.call_tool(
            "search_fortran_docs",
            {"query": "query", "limit": 3, "source_id": "test-source"},
        )
    )
    read = asyncio.run(mcp.call_tool("read_fortran_chunk", {"chunk_id": expected.chunk_id}))
    resource = asyncio.run(mcp.read_resource(f"fortran-docs://chunks/{expected.chunk_id}"))

    tool_result = cast("CallToolResult", searched)
    read_result = cast("CallToolResult", read)
    assert tool_result.structured_content == {"result": [expected.model_dump(mode="json")]}
    assert read_result.structured_content == expected.model_dump(mode="json")
    assert expected.chunk_id in next(iter(cast("Iterable[Any]", resource))).content


def test_search_tool_filters_source_applicability(monkeypatch: Any) -> None:
    ecosystem = SearchResult(
        chunk_id="b" * 32,
        score=1,
        source_id="fpm",
        source_title="fpm",
        document_type=DocumentType.ECOSYSTEM_GUIDE,
        authority=SourceAuthority.OFFICIAL,
        topics=("build-system",),
        compilers=("gfortran",),
        fortran_versions=("Fortran 2018",),
        version="1",
        revision="v1",
        path="guide.md",
        headings=("Guide",),
        line_start=1,
        line_end=1,
        text="Build",
        url=HttpUrl("https://example.com/build"),
    )

    class FakeProvider:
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
            assert limit == 5
            assert (document_type, authority, topic) == (
                "ecosystem-guide",
                "official",
                "build-system",
            )
            assert (compiler, source_version, fortran_version) == (
                "gfortran",
                "1",
                "Fortran 2018",
            )
            return (ecosystem,)

        def get_chunk(self, chunk_id: str) -> SearchResult:
            return ecosystem

    monkeypatch.setattr("fortran_mcp.server.search_provider", FakeProvider)
    searched = asyncio.run(
        mcp.call_tool(
            "search_fortran_docs",
            {
                "query": "build",
                "document_type": "ecosystem-guide",
                "authority": "official",
                "topic": "build-system",
                "compiler": "gfortran",
                "source_version": "1",
                "fortran_version": "Fortran 2018",
            },
        )
    )

    tool_result = cast("CallToolResult", searched)
    assert tool_result.structured_content == {"result": [ecosystem.model_dump(mode="json")]}


@pytest.mark.parametrize("mode", ["lexical", "semantic", "hybrid"])
def test_search_tool_filters_before_candidate_cutoff(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, mode: str
) -> None:
    expected = _chunk(
        "0" * 32,
        source_id="gfortran-16.2.0-manual",
        revision="gcc-16.2.0",
        path="manual/Fortran-Dialect-Options.md",
        headings=("Compiler options",),
        text="Compile OpenMP directives with -fopenmp.",
    )
    distractors = [
        _chunk(
            f"{i:032x}",
            source_id="fortran-lang-intrinsics-reference",
            revision="36d35714a4bc4e7d77183ecdfe09ed7107f3fff2",
            path="manual/TEAM_NUMBER.md",
            headings=("OpenMP",),
            text="OpenMP",
        )
        for i in range(1, 22)
    ]
    chunks = tmp_path / "chunks"
    chunks.mkdir()
    (chunks / "fixtures.jsonl").write_text(
        "".join(chunk.model_dump_json() + "\n" for chunk in [*distractors, expected]),
        encoding="utf-8",
    )
    lexical_index = tmp_path / "core.db"
    build_index(tmp_path, lexical_index)
    lexical = SQLiteSearchProvider(lexical_index)
    provider: SearchProvider = lexical
    if mode != "lexical":
        model = FakeEmbeddingModel()
        semantic_index = tmp_path / "semantic.db"
        build_semantic_index(model, lexical_index=lexical_index, destination=semantic_index)
        semantic = SemanticSearchProvider(
            model, semantic_index=semantic_index, lexical_index=lexical_index
        )
        provider = semantic if mode == "semantic" else HybridSearchProvider(lexical, semantic)
    monkeypatch.setattr("fortran_mcp.server.search_provider", lambda: provider)

    def call(limit: int, **filters: str) -> list[str]:
        result = cast(
            "CallToolResult",
            asyncio.run(
                mcp.call_tool("search_fortran_docs", {"query": "OpenMP", "limit": limit, **filters})
            ),
        )
        assert not result.is_error
        assert result.structured_content is not None
        return [str(item["chunk_id"]) for item in result.structured_content["result"]]

    unfiltered = call(20)
    assert len(unfiltered) == 20
    assert expected.id not in unfiltered
    filters = {
        "document_type": "compiler-manual",
        "authority": "official",
        "topic": "compiler-options",
    }
    for name, value in filters.items():
        assert call(1, **{name: value}) == [expected.id]
    assert call(1, **filters) == [expected.id]
    assert call(1, source_id=distractors[0].source_id, **filters) == []
    assert call(
        1, document_type="Compiler-Manual", authority="Official", topic="Compiler-Options"
    ) == [expected.id]
    assert call(1, authority="Offic") == []
    assert call(1, source_id=expected.source_id.upper(), **filters) == []


def test_serve_stdio_runs_without_transport_arguments(monkeypatch: Any) -> None:
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    monkeypatch.setattr(mcp, "run", lambda *args, **kwargs: calls.append((args, kwargs)))
    monkeypatch.setattr("fortran_mcp.server.signal.signal", lambda *_args: None)
    monkeypatch.setenv("FORTRAN_MCP_AUTO_INSTALL", "0")

    serve_stdio()

    assert calls == [((), {})]


def test_server_exits_cleanly_when_provisioning_fails(monkeypatch: Any) -> None:
    monkeypatch.setattr(mcp, "run", lambda *args, **kwargs: pytest.fail("server started"))
    monkeypatch.setattr(
        "fortran_mcp.provision.offer_data_install",
        lambda **_kwargs: ProvisionResult.FAILED,
    )

    with pytest.raises(SystemExit) as excinfo:
        serve_stdio()

    assert excinfo.value.code == 1


def test_server_exits_cleanly_when_provisioning_is_skipped(monkeypatch: Any) -> None:
    monkeypatch.setattr(mcp, "run", lambda *args, **kwargs: pytest.fail("server started"))
    monkeypatch.setattr(
        "fortran_mcp.provision.offer_data_install",
        lambda **_kwargs: ProvisionResult.SKIPPED,
    )

    with pytest.raises(SystemExit) as excinfo:
        serve_stdio()

    assert excinfo.value.code == 0


def test_serve_http_configures_streamable_http_security(monkeypatch: Any) -> None:
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    monkeypatch.setattr(mcp, "run", lambda *args, **kwargs: calls.append((args, kwargs)))
    monkeypatch.setenv("FORTRAN_MCP_AUTO_INSTALL", "0")

    serve_http(
        host="0.0.0.0",
        port=9000,
        path="/fortran",
        allowed_hosts=["docs.example.com"],
    )

    args, kwargs = calls[0]
    assert args == ("streamable-http",)
    assert kwargs["host"] == "0.0.0.0"
    assert kwargs["port"] == 9000
    assert kwargs["streamable_http_path"] == "/fortran"
    assert kwargs["transport_security"].enable_dns_rebinding_protection is True
    assert kwargs["transport_security"].allowed_hosts == ["docs.example.com"]
