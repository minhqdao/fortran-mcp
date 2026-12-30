"""Opt-in end-to-end tests for a built Docker image.

Build the image, then run these tests against it:

    docker build -t fortran-mcp .
    FORTRAN_MCP_DOCKER_IMAGE=fortran-mcp uv run pytest tests/test_docker.py

Set FORTRAN_MCP_DOCKER_PROVIDER when the image was built with a default provider other than
lexical, and FORTRAN_MCP_DOCKER_BUNDLES=core when it was built with
--build-arg FORTRAN_MCP_DATA_BUNDLES=core.
"""

import asyncio
import json
import os
import shutil
import subprocess
import time
import urllib.error
import urllib.request
from collections.abc import Iterator
from typing import Any

import pytest
from mcp import ClientSession, StdioServerParameters
from mcp import types as mcp_types
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamable_http_client

IMAGE = os.environ.get("FORTRAN_MCP_DOCKER_IMAGE", "")
# The image's default provider, chosen with --build-arg FORTRAN_MCP_SEARCH_PROVIDER.
DEFAULT_PROVIDER = os.environ.get("FORTRAN_MCP_DOCKER_PROVIDER", "lexical")
# The image's data packages, chosen with --build-arg FORTRAN_MCP_DATA_BUNDLES.
BUNDLES = os.environ.get("FORTRAN_MCP_DOCKER_BUNDLES", "core,semantic")
CORE_ONLY = BUNDLES == "core"
MODEL_CACHE = "/opt/fortran-mcp/models/models--Qdrant--bge-small-en-v1.5-onnx-Q"
MODEL_NOTICE = "/usr/share/doc/fortran-mcp/model-licenses/bge-small-en-v1.5.txt"

pytestmark = pytest.mark.skipif(
    not IMAGE or shutil.which("docker") is None,
    reason="set FORTRAN_MCP_DOCKER_IMAGE to a built image to run Docker tests",
)
SEMANTIC_REQUIRED = pytest.mark.skipif(
    CORE_ONLY, reason="semantic data package is not installed in this image"
)

SUPPORTED_QUERY = "How do I add OpenMP as a dependency in fpm?"
# A reviewed negative benchmark case: the corpus does not cover it.
UNSUPPORTED_QUERY = "CUDA Fortran unified memory"
TIMEOUT = 60.0


def _docker(*arguments: str, timeout: float = 120) -> str:
    completed = subprocess.run(
        ["docker", *arguments], check=True, capture_output=True, text=True, timeout=timeout
    )
    return completed.stdout


def _results(result: mcp_types.CallToolResult) -> list[dict[str, Any]]:
    assert result.is_error is False, result.content
    assert result.structured_content is not None
    results: list[dict[str, Any]] = result.structured_content["result"]
    return results


async def _assert_search_round_trip(session: ClientSession, provider: str) -> None:
    initialized = await session.initialize()
    assert initialized.server_info.name == "Fortran MCP"
    tools = await session.list_tools()
    assert [tool.name for tool in tools.tools] == ["search_fortran_docs", "read_fortran_chunk"]

    found = _results(
        await session.call_tool(
            "search_fortran_docs",
            {"query": SUPPORTED_QUERY, "limit": 3},
            read_timeout_seconds=TIMEOUT,
        )
    )
    assert found, f"{provider} search returned no passages"
    assert all(item["url"].startswith("https://") for item in found)
    assert any(item["source_id"].startswith("fpm-") for item in found)

    chunk = await session.read_resource(f"fortran-docs://chunks/{found[0]['chunk_id']}")
    assert isinstance(chunk.contents[0], mcp_types.TextResourceContents)
    assert json.loads(chunk.contents[0].text)["chunk_id"] == found[0]["chunk_id"]

    sources = await session.read_resource("fortran-docs://sources")
    assert isinstance(sources.contents[0], mcp_types.TextResourceContents)
    assert len(json.loads(sources.contents[0].text)["sources"]) >= 23

    if provider == "hybrid":
        abstained = await session.call_tool(
            "search_fortran_docs", {"query": UNSUPPORTED_QUERY}, read_timeout_seconds=TIMEOUT
        )
        assert _results(abstained) == []


@SEMANTIC_REQUIRED
def test_image_runs_unprivileged_with_every_provider_ready() -> None:
    assert _docker("run", "--rm", IMAGE, "id", "-u").strip() != "0"
    report = json.loads(
        _docker("run", "--rm", "--network", "none", IMAGE, "fortran-mcp", "doctor", "--json")
    )
    assert report["search_provider"] == DEFAULT_PROVIDER
    assert report["data"]["lexical_ready"] is True
    assert report["data"]["semantic_ready"] is True
    assert report["data"]["hybrid_ready"] is True
    bundles = {bundle["role"]: bundle for bundle in report["data"]["bundles"]}
    assert bundles["core"]["valid"] is True
    assert bundles["semantic"]["valid"] is True
    verified = _docker("run", "--rm", "--network", "none", IMAGE, "fortran-mcp", "doctor")
    assert "core" in verified
    assert "semantic" in verified
    licenses = _docker("run", "--rm", IMAGE, "ls", "/opt/fortran-mcp/data/licenses").split()
    assert any(name.startswith("gfortran-") and name.endswith("-manual.txt") for name in licenses)


@pytest.mark.skipif(not CORE_ONLY, reason="set FORTRAN_MCP_DOCKER_BUNDLES=core for this image")
def test_core_only_image_has_lexical_data_without_semantic() -> None:
    assert _docker("run", "--rm", IMAGE, "id", "-u").strip() != "0"
    report = json.loads(
        _docker("run", "--rm", "--network", "none", IMAGE, "fortran-mcp", "doctor", "--json")
    )
    assert report["search_provider"] == DEFAULT_PROVIDER
    assert report["data"]["lexical_ready"] is True
    assert report["data"]["semantic_ready"] is False
    assert report["data"]["hybrid_ready"] is False
    bundles = {bundle["role"]: bundle for bundle in report["data"]["bundles"]}
    assert bundles["core"]["valid"] is True
    assert bundles["semantic"]["installed"] is False
    _docker(
        "run",
        "--rm",
        "--network",
        "none",
        IMAGE,
        "sh",
        "-c",
        f'test ! -e "{MODEL_CACHE}" && test ! -e "{MODEL_NOTICE}"',
    )


@SEMANTIC_REQUIRED
def test_image_ships_notice_for_the_bundled_embedding_model() -> None:
    revision = _docker("run", "--rm", IMAGE, "cat", f"{MODEL_CACHE}/refs/main").strip()
    notice = _docker("run", "--rm", IMAGE, "cat", MODEL_NOTICE)
    assert f"revision {revision}" in notice
    assert "MIT License" in notice
    assert "Copyright (c) 2022 staoxiao" in notice


@pytest.mark.parametrize("provider", ["hybrid", "semantic", "lexical"])
def test_stdio_server_searches_offline_on_read_only_root(provider: str) -> None:
    if CORE_ONLY and provider != "lexical":
        pytest.skip("semantic data package is not installed in this image")
    parameters = StdioServerParameters(
        command="docker",
        args=[
            "run",
            "-i",
            "--rm",
            "--network",
            "none",
            "--read-only",
            "--tmpfs",
            "/tmp",
            "--env",
            f"FORTRAN_MCP_SEARCH_PROVIDER={provider}",
            IMAGE,
            "fortran-mcp",
        ],
    )

    async def exercise() -> None:
        async with (
            stdio_client(parameters) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await _assert_search_round_trip(session, provider)

    asyncio.run(exercise())


@pytest.fixture
def http_container() -> Iterator[str]:
    if CORE_ONLY:
        pytest.skip("semantic data package is not installed in this image")
    container = _docker(
        "run",
        "--detach",
        "--rm",
        "--read-only",
        "--tmpfs",
        "/tmp",
        "--env",
        "FORTRAN_MCP_SEARCH_PROVIDER=hybrid",
        "--publish",
        "127.0.0.1::1957",
        IMAGE,
    ).strip()
    try:
        deadline = time.monotonic() + 60
        status = ""
        while time.monotonic() < deadline:
            status = _docker("inspect", "--format", "{{.State.Health.Status}}", container).strip()
            if status == "healthy":
                break
            time.sleep(1)
        assert status == "healthy", _docker("logs", container)
        address = _docker("port", container, "1957/tcp").splitlines()[0].strip()
        yield f"http://{address}/mcp"
    finally:
        subprocess.run(["docker", "stop", container], capture_output=True, check=False)


def test_http_server_serves_hybrid_search_and_rejects_foreign_hosts(http_container: str) -> None:
    async def exercise() -> None:
        async with (
            streamable_http_client(http_container) as (read_stream, write_stream),
            ClientSession(read_stream, write_stream) as session,
        ):
            await _assert_search_round_trip(session, "hybrid")

    asyncio.run(exercise())

    rebinding = urllib.request.Request(
        http_container,
        data=json.dumps({"jsonrpc": "2.0", "id": 1, "method": "ping"}).encode(),
        headers={
            "Host": "attacker.example",
            "Accept": "application/json, text/event-stream",
            "Content-Type": "application/json",
        },
        method="POST",
    )
    with pytest.raises(urllib.error.HTTPError) as rejected:
        urllib.request.urlopen(rebinding, timeout=10)
    rejected.value.close()
    assert rejected.value.code == 421
