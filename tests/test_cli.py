"""Tests for the unified Fortran MCP command line."""

import json
from pathlib import Path
from typing import Any

import pytest
from pytest import CaptureFixture

from fortran_mcp.cli import main


def test_cli_preserves_no_argument_stdio_behavior(monkeypatch: Any) -> None:
    calls: list[tuple[tuple[Any, ...], dict[str, Any]]] = []
    monkeypatch.setattr(
        "fortran_mcp.server.serve_stdio",
        lambda *args, **kwargs: calls.append((args, kwargs)),
    )

    main([])

    assert calls == [((), {})]


def test_cli_searches_the_configured_data_directory(
    tmp_path: Path, monkeypatch: Any, capsys: CaptureFixture[str]
) -> None:
    from fortran_mcp.documents import DocumentChunk
    from fortran_mcp.search import build_index

    chunk = DocumentChunk(
        id="a" * 32,
        source_id="fpm-0.13.0-docs",
        revision="5097350c24ea7b5ceec233714f5a2604f79d0c02",
        path="pages/how-to/compute-pi-openmp.md",
        headings=("Computing PI with OpenMP",),
        line_start=17,
        line_end=29,
        text='Add the OpenMP metapackage with `dependencies.openmp = "*"`.',
        sha256="b" * 64,
    )
    chunk_dir = tmp_path / "chunks"
    chunk_dir.mkdir()
    (chunk_dir / "fpm-0.13.0-docs.jsonl").write_text(
        json.dumps(chunk.model_dump(mode="json")) + "\n", encoding="utf-8"
    )
    build_index(tmp_path)
    monkeypatch.setenv("FORTRAN_MCP_DATA_DIR", str(tmp_path))

    main(["search", "OpenMP dependency", "--limit", "1"])

    output = capsys.readouterr().out
    assert "Computing PI with OpenMP" in output
    assert chunk.text in output

    main(["search", "OpenMP dependency", "--json"])

    payload = json.loads(capsys.readouterr().out)
    assert [item["chunk_id"] for item in payload] == [chunk.id]

    for flag, matching, mismatching in (
        ("--document-type", "Ecosystem-Guide", "compiler-manual"),
        ("--authority", "Official", "community"),
        ("--topic", "Build-System", "intrinsics"),
    ):
        main(["search", "OpenMP dependency", "--json", flag, matching])
        payload = json.loads(capsys.readouterr().out)
        assert [item["chunk_id"] for item in payload] == [chunk.id]

        main(["search", "OpenMP dependency", "--json", flag, mismatching])
        assert json.loads(capsys.readouterr().out) == []


def test_cli_search_reports_missing_data(
    tmp_path: Path, monkeypatch: Any, capsys: CaptureFixture[str]
) -> None:
    monkeypatch.setenv("FORTRAN_MCP_DATA_DIR", str(tmp_path))

    with pytest.raises(SystemExit) as exit_info:
        main(["search", "OpenMP"])

    assert exit_info.value.code == 1
    assert "not installed" in capsys.readouterr().err


def test_cli_search_uses_configured_provider(monkeypatch: Any, capsys: CaptureFixture[str]) -> None:
    calls: list[tuple[str, dict[str, Any]]] = []

    class FakeProvider:
        def search(self, query: str, **filters: Any) -> tuple[Any, ...]:
            calls.append((query, filters))
            return ()

    monkeypatch.setattr("fortran_mcp.cli.create_search_provider", FakeProvider)

    main(["search", "OpenMP", "--compiler", "gfortran", "--source-version", "16.2"])

    assert calls == [
        (
            "OpenMP",
            {
                "limit": 5,
                "source_id": None,
                "compiler": "gfortran",
                "source_version": "16.2",
                "fortran_version": None,
                "document_type": None,
                "authority": None,
                "topic": None,
            },
        )
    ]
    assert capsys.readouterr().out.strip() == "No matching passages."


def test_cli_search_reports_provider_error(monkeypatch: Any, capsys: CaptureFixture[str]) -> None:
    def fail() -> Any:
        raise RuntimeError("fastembed missing")

    monkeypatch.setattr("fortran_mcp.cli.create_search_provider", fail)

    with pytest.raises(SystemExit) as exit_info:
        main(["search", "OpenMP"])

    assert exit_info.value.code == 1
    assert "fastembed missing" in capsys.readouterr().err


def test_cli_routes_data_subcommands(monkeypatch: Any) -> None:
    calls: list[list[str]] = []
    monkeypatch.setattr("fortran_mcp.cli.data_cli.main", lambda args: calls.append(list(args)))

    main(["data", "status", "--json"])

    assert calls == [["status", "--json"]]


def test_cli_exposes_first_run_commands(capsys: CaptureFixture[str]) -> None:
    main(["--help"])

    output = capsys.readouterr().out
    assert "{serve,search,data,doctor,source}" in output
    assert "With no command, starts the stdio MCP server" in output


def test_cli_prints_version_without_starting_server(
    monkeypatch: Any, capsys: CaptureFixture[str]
) -> None:
    monkeypatch.setattr("fortran_mcp.cli.diagnostics.server_version", lambda: "1.2.3")
    monkeypatch.setattr(
        "fortran_mcp.server.serve_stdio",
        lambda: pytest.fail("server started"),
    )

    main(["--version"])

    assert capsys.readouterr().out.strip() == "1.2.3"


def test_cli_routes_doctor_source_and_serve(monkeypatch: Any) -> None:
    calls: list[tuple[str, Any]] = []
    monkeypatch.setattr(
        "fortran_mcp.cli.diagnostics.main",
        lambda args: calls.append(("doctor", list(args))),
    )
    monkeypatch.setattr(
        "fortran_mcp.cli.source_cli.main",
        lambda args: calls.append(("source", list(args))),
    )
    monkeypatch.setattr(
        "fortran_mcp.server.serve_http",
        lambda **kwargs: calls.append(("serve", kwargs)),
    )

    main(["doctor", "--json"])
    main(["source", "list"])
    main(["serve", "--port", "9000", "--allowed-host", "docs.example.com"])

    assert calls == [
        ("doctor", ["--json"]),
        ("source", ["list"]),
        (
            "serve",
            {
                "host": "127.0.0.1",
                "port": 9000,
                "path": "/mcp",
                "allowed_hosts": ["docs.example.com"],
            },
        ),
    ]


def test_cli_rejects_transport_flag(monkeypatch: Any, capsys: CaptureFixture[str]) -> None:
    monkeypatch.setattr(
        "fortran_mcp.server.serve_http",
        lambda **_kwargs: pytest.fail("server started"),
    )

    with pytest.raises(SystemExit):
        main(["serve", "--transport", "stdio"])

    assert "unrecognized arguments: --transport stdio" in capsys.readouterr().err


def test_cli_rejects_http_flags_without_serve(capsys: CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit):
        main(["--port", "9000"])

    assert "unknown command: --port" in capsys.readouterr().err
