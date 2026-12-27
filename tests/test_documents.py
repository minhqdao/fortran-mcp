"""Tests for deterministic document normalization and chunking."""

import tarfile
from io import BytesIO
from itertools import pairwise
from pathlib import Path

import pytest

from fortran_mcp.documents import (
    MAX_CHUNK_CHARS,
    DocumentBuildError,
    DocumentChunk,
    _commonmark_open_fence,
    build_documents,
)
from fortran_mcp.ingest import ingest_source
from fortran_mcp.sources import Source, load_registry

REGISTRY_PATH = Path(__file__).parents[1] / "docs" / "sources.toml"


def _source() -> Source:
    return load_registry(REGISTRY_PATH).sources[0]


def _archive(
    source: Source,
    content: bytes,
    include_content: bytes = b'name = "demo"\n',
    extra_files: dict[str, bytes] | None = None,
) -> bytes:
    buffer = BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        files = {
            f"{source.archive_root}/pages/guide.md": content,
            f"{source.archive_root}/src/example.toml": include_content,
            **{f"{source.archive_root}/{name}": data for name, data in (extra_files or {}).items()},
        }
        for name, file_content in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(file_content)
            archive.addfile(member, BytesIO(file_content))
    return buffer.getvalue()


def _build_chunks(
    content: bytes,
    tmp_path: Path,
    include_content: bytes = b'name = "demo"\n',
    extra_files: dict[str, bytes] | None = None,
) -> tuple[DocumentChunk, ...]:
    source = _source()
    archive = _archive(source, content, include_content, extra_files)
    ingest_source(source, tmp_path, downloader=lambda _url, _timeout, _limit: archive)
    return build_documents(source.id, tmp_path)


def _assert_well_formed_chunks(
    chunks: list[DocumentChunk] | tuple[DocumentChunk, ...], content: bytes
) -> None:
    lines = content.decode("utf-8").splitlines()
    assert all(len(chunk.text) <= MAX_CHUNK_CHARS for chunk in chunks)
    assert all(_commonmark_open_fence(chunk.text) is None for chunk in chunks)
    assert all(lines[chunk.line_start - 1].strip() for chunk in chunks)
    assert all(lines[chunk.line_end - 1].strip() for chunk in chunks)
    assert all(left.line_end < right.line_start for left, right in pairwise(chunks))


def _ingest_fixture(tmp_path: Path) -> None:
    source = _source()
    content = (
        b"---\ntitle: Guide\n---\n# Guide\nIntro.\n\n## Build\n"
        b"```{literalinclude} ../src/example.toml\n```\n"
    )
    archive = _archive(source, content)
    ingest_source(source, tmp_path, downloader=lambda _url, _timeout, _limit: archive)


def test_build_preserves_headings_and_source_lines(tmp_path: Path) -> None:
    _ingest_fixture(tmp_path)

    chunks = build_documents("fpm-0.13.0-docs", tmp_path)

    assert [chunk.headings for chunk in chunks] == [("Guide",), ("Guide", "Build")]
    assert chunks[0].line_start == 4
    assert chunks[1].line_start == 7
    assert "title: Guide" not in chunks[0].text
    assert 'name = "demo"' in chunks[1].text
    assert chunks[1].included_paths == ("src/example.toml",)


def test_build_is_deterministic(tmp_path: Path) -> None:
    _ingest_fixture(tmp_path)

    first = build_documents("fpm-0.13.0-docs", tmp_path)
    first_output = (tmp_path / "chunks/fpm-0.13.0-docs.jsonl").read_bytes()
    second = build_documents("fpm-0.13.0-docs", tmp_path)

    assert first == second
    assert first_output == (tmp_path / "chunks/fpm-0.13.0-docs.jsonl").read_bytes()


def test_build_rejects_modified_raw_content(tmp_path: Path) -> None:
    _ingest_fixture(tmp_path)
    document = tmp_path / "raw/fpm-0.13.0-docs/pages/guide.md"
    document.write_text("modified", encoding="utf-8")

    with pytest.raises(DocumentBuildError, match="checksum mismatch"):
        build_documents("fpm-0.13.0-docs", tmp_path)


def test_build_rejects_invalid_ingestion_record_cleanly(tmp_path: Path) -> None:
    records = tmp_path / "records"
    records.mkdir()
    (records / "fpm-0.13.0-docs.json").write_text("not json")

    with pytest.raises(DocumentBuildError, match="invalid ingestion record"):
        build_documents("fpm-0.13.0-docs", tmp_path)


def test_long_section_does_not_orphan_its_heading(tmp_path: Path) -> None:
    source = _source()
    content = (
        "# Options\n\n" + "\n".join(f"- option {index}: " + "x" * 120 for index in range(50))
    ).encode()
    archive = _archive(source, content)
    ingest_source(source, tmp_path, downloader=lambda _url, _timeout, _limit: archive)

    chunks = build_documents(source.id, tmp_path)

    assert chunks[0].text.startswith("# Options\n\n- option 0:")
    assert all(chunk.text != "# Options" for chunk in chunks)


def test_build_keeps_small_api_metadata_with_procedure_context(tmp_path: Path) -> None:
    source = _source()
    content = b"""# API

## parse

### Status

Experimental

### Description

Parses an input value.

### Syntax

`result = parse(input)`

### Class

Pure function.

### Arguments

`input`: the value to parse.

### Result value

The parsed value.
"""
    ingest_source(
        source,
        tmp_path,
        downloader=lambda _url, _timeout, _limit: _archive(source, content),
    )

    chunks = build_documents(source.id, tmp_path)

    assert len(chunks) == 3
    assert chunks[0].headings == ("API", "parse")
    assert "### Status\n\nExperimental" in chunks[0].text
    assert "### Class\n\nPure function." in chunks[2].text
    assert "### Result value\n\nThe parsed value." in chunks[2].text


def test_long_sections_split_within_character_budget(tmp_path: Path) -> None:
    paragraphs = "\n\n".join(f"Paragraph {index}: " + "x" * 90 for index in range(40))
    content = ("# Guide\n\n" + paragraphs).encode()

    chunks = _build_chunks(content, tmp_path)

    assert len(chunks) > 1
    assert all(len(chunk.text) <= MAX_CHUNK_CHARS for chunk in chunks)
    ranges = [(chunk.line_start, chunk.line_end) for chunk in chunks]
    assert all(left[1] < right[0] for left, right in pairwise(ranges))


def test_expanded_literal_includes_count_toward_the_budget(tmp_path: Path) -> None:
    include = "```{literalinclude} ../src/example.toml\n```"
    content = ("# Guide\n\n" + "\n\n".join([include] * 5)).encode()

    chunks = _build_chunks(content, tmp_path, include_content=b"z" * 500 + b"\n")

    assert len(chunks) > 1
    assert all(len(chunk.text) <= MAX_CHUNK_CHARS for chunk in chunks)
    assert all("{literalinclude}" not in chunk.text for chunk in chunks)
    assert any("```toml" in chunk.text for chunk in chunks)


def test_splits_prefer_boundaries_outside_code_fences(tmp_path: Path) -> None:
    block = "```fortran\n" + "\n".join("! " + "y" * 78 for _ in range(5)) + "\n```"
    content = ("# Guide\n\n" + "\n\n".join([block] * 5)).encode()

    chunks = _build_chunks(content, tmp_path)

    assert len(chunks) > 1
    assert all(len(chunk.text) <= MAX_CHUNK_CHARS for chunk in chunks)
    assert all(chunk.text.count("```") % 2 == 0 for chunk in chunks)


def test_oversized_single_fence_splits_at_inner_blanks_and_stays_balanced(
    tmp_path: Path,
) -> None:
    blocks = [
        "\n".join(f"! {block}-{index:03d} " + "y" * 60 for index in range(6)) for block in range(5)
    ]
    content = "# Guide\n\n```fortran\n" + "\n\n".join(blocks) + "\n```\n"
    raw = content.encode()
    chunks = _build_chunks(raw, tmp_path)

    assert len(chunks) > 1
    _assert_well_formed_chunks(chunks, raw)
    assert all("```fortran" in chunk.text for chunk in chunks)
    assert all(chunk.headings == ("Guide",) for chunk in chunks)
    # Splits land at the blank lines between code blocks, not mid-comment.
    lines = content.splitlines()
    assert any(
        chunk.line_start > 1 and not lines[chunk.line_start - 2].strip() for chunk in chunks[1:]
    )


@pytest.mark.parametrize("marker", ["~~~", "````"])
def test_oversized_fence_uses_matching_marker_length(tmp_path: Path, marker: str) -> None:
    code = "\n".join(f"! {index:03d} " + "y" * 70 for index in range(40))
    content = f"# Guide\n\n{marker}fortran\n{code}\n{marker}\n"
    raw = content.encode()

    chunks = _build_chunks(raw, tmp_path)

    assert len(chunks) > 1
    _assert_well_formed_chunks(chunks, raw)
    assert all(f"{marker}fortran" in chunk.text for chunk in chunks)
    assert all(chunk.text.rstrip().endswith(marker) for chunk in chunks)


def test_nonstandard_fence_wrappers_do_not_invert_parity(tmp_path: Path) -> None:
    code = "\n".join(f"! {index:03d} " + "y" * 70 for index in range(40))
    raw = (
        f"# Guide\n\n{{small```text\nsmall output\n```}}\n\n## Code\n\n```fortran\n{code}\n```\n"
    ).encode()

    chunks = _build_chunks(raw, tmp_path)

    assert len(chunks) > 1
    _assert_well_formed_chunks(chunks, raw)
    assert not any("```\n```fortran" in chunk.text for chunk in chunks)
    assert all(
        "```fortran" in chunk.text
        for chunk in chunks
        if "! 000" in chunk.text or "! 03" in chunk.text
    )


def test_literal_include_stays_atomic(tmp_path: Path) -> None:
    include = "```{literalinclude} ../src/example.toml\n:language: toml\n```"
    filler = ("\n".join(f"line {index} " + "z" * 60 for index in range(30)) + "\n\n") * 2
    raw = f"# Guide\n\n{filler}{include}\n\n{filler}".encode()

    chunks = _build_chunks(raw, tmp_path, include_content=b'name = "demo"\n')

    _assert_well_formed_chunks(chunks, raw)
    assert all("{literalinclude}" not in chunk.text for chunk in chunks)
    assert sum(len(chunk.included_paths) for chunk in chunks) == 1
    assert any('```toml\nname = "demo"\n```' in chunk.text for chunk in chunks)


def test_literal_includes_are_never_dropped_at_section_or_budget_cuts(tmp_path: Path) -> None:
    filler = "\n".join(f"text {index} " + "x" * 90 for index in range(18))
    directives = []
    extra: dict[str, bytes] = {}
    for index in range(5):
        rel = f"src/tutorial/file_{index}.f90"
        extra[rel] = f"program demo_{index}\nend program demo_{index}\n".encode()
        closing = "   ```" if index % 2 else "```"
        directives.append(
            f"## Step {index}\n\nText before include {index}.\n\n"
            f"```{{literalinclude}} ../{rel}\n:language: fortran\n:linenos:\n{closing}"
        )
    parts = [f"# Guide\n\n{filler}"]
    for directive in directives:
        parts.append(f"{directive}\n\n{filler}")
    raw = "\n\n".join(parts).encode()

    chunks = _build_chunks(raw, tmp_path, extra_files=extra)

    _assert_well_formed_chunks(chunks, raw)
    expected_paths = {f"src/tutorial/file_{index}.f90": 1 for index in range(5)}
    found: dict[str, int] = {}
    for chunk in chunks:
        assert "{literalinclude}" not in chunk.text
        assert ":language: fortran" not in chunk.text
        for path in chunk.included_paths:
            found[path] = found.get(path, 0) + 1
    assert found == expected_paths
    for index in range(5):
        assert any(f"program demo_{index}" in chunk.text for chunk in chunks)


@pytest.mark.parametrize("trailing", ["\n", ""])
def test_eof_footnote_closer_does_not_leave_open_fence(tmp_path: Path, trailing: str) -> None:
    code = "\n".join(f"! line {index:02d} " + "y" * 60 for index in range(40))
    raw = f"# Example\n\n```fortran\n{code}\n```[1]{trailing}".encode()
    chunks = _build_chunks(raw, tmp_path)
    assert len(chunks) > 1
    _assert_well_formed_chunks(chunks, raw)


def test_info_fence_line_inside_code_block_does_not_nest(tmp_path: Path) -> None:
    inner = "\n".join(f"print *, {index} " + "z" * 50 for index in range(20))
    raw = (
        f"# Callbacks\n\n```python\n>>> run()\n{inner}\n```text\nresult = 1\n```\n\n"
        "Trailing prose after the python block that must sit outside any fence.\n"
        + "\n".join(f"More explanation {index} " + "w" * 70 for index in range(30))
        + "\n\n## Next section\n\nBody of next section.\n"
    ).encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any("Trailing prose after the python block" in chunk.text for chunk in chunks)
    assert any(chunk.headings == ("Callbacks", "Next section") for chunk in chunks)


def test_tilde_lines_inside_backtick_fence_do_not_open_nested_fence(tmp_path: Path) -> None:
    raw = (
        "# Guide\n\n```fortran\nreal :: x\n~~~\n"
        + "call step(x) ! "
        + "q" * 1500
        + "\nend\n```\n\n## After\n\nParagraph after the code fence.\n"
    ).encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(
        chunk.headings == ("Guide", "After") and "Paragraph after" in chunk.text for chunk in chunks
    )


@pytest.mark.parametrize(
    ("lead", "block"),
    [
        (
            "The distinguishability rules are:",
            "> Two dummy arguments are distinguishable if\n"
            "> they differ in type or kind.\n"
            "> They are not distinguishable otherwise.",
        ),
        (
            "The available options are:",
            "\n".join(f"- option {index}: " + "z" * 60 for index in range(3)),
        ),
        (
            "The available options are:",
            "| Name | Meaning |\n|---|---|\n| one | first |\n| two | second |",
        ),
    ],
)
def test_short_lead_in_stays_with_quote_list_or_table(
    tmp_path: Path, lead: str, block: str
) -> None:
    filler = "Intro paragraph: " + "x" * 1350 + "."
    trailing = "Trailing paragraph: " + "y" * 200 + "."
    raw = f"# Guide\n\n{filler}\n\n{lead}\n\n{block}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert len(chunks) > 1
    assert any(lead in chunk.text and block.splitlines()[0] in chunk.text for chunk in chunks)
    assert not any(chunk.text.rstrip().endswith(lead) for chunk in chunks)


def test_rebalanced_split_keeps_lead_in_with_table(tmp_path: Path) -> None:
    description = "Description paragraph: " + "q" * 700 + "."
    table = (
        "*Specific names*:\n\n"
        "| Name | Argument | Return type | Standard |\n"
        "|---|---|---|---|\n"
        + "\n".join(
            f"| `F{index}(X)` | `INTEGER(4) X` | `INTEGER(4)` | Fortran 77 and later |"
            for index in range(12)
        )
    )
    tail = (
        "*Standard*:\n\nFortran 77 and later.\n\n"
        "*See also*:\n\n[`OTHER` — Other function](OTHER.html)"
    )
    raw = f"# MAX\n\n{description}\n\n{table}\n\n{tail}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(
        "*Specific names*:" in chunk.text and "| Name | Argument |" in chunk.text
        for chunk in chunks
    )
    assert not any(chunk.text.rstrip().endswith("*Specific names*:") for chunk in chunks)


def test_long_lead_in_stays_with_previous_chunk(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1000 + "."
    lead = "Lead-in sentence: " + "y" * 340 + "."
    block = "\n".join(f"- option {index}: " + "z" * 60 for index in range(3))
    trailing = "Trailing paragraph: " + "t" * 200 + "."
    raw = f"# Guide\n\n{filler}\n\n{lead}\n\n{block}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(chunk.text.rstrip().endswith(lead) for chunk in chunks)
    assert not any(lead in chunk.text and "- option 0" in chunk.text for chunk in chunks)


def test_lead_in_occupying_whole_chunk_is_not_moved(tmp_path: Path) -> None:
    lead = "Short lead-in:"
    block = "- option: " + "z" * 1580
    trailing = "Trailing paragraph: " + "t" * 200 + "."
    raw = f"# Guide\n\n{lead}\n\n{block}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert len(chunks) > 1
    assert chunks[0].text.rstrip().endswith(lead)
    assert "- option" not in chunks[0].text
    assert chunks[1].text.startswith("- option")


def test_lead_in_not_moved_when_block_exceeds_chunk_cap(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1200 + "."
    lead = "The available options are:"
    block = "- option: " + "z" * 1570
    trailing = "Trailing paragraph: " + "t" * 500 + "."
    raw = f"# Guide\n\n{filler}\n\n{lead}\n\n{block}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(chunk.text.rstrip().endswith(lead) for chunk in chunks)
    assert not any(lead in chunk.text and "- option" in chunk.text for chunk in chunks)


def test_heading_lead_in_is_not_moved(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1350 + "."
    block = "- option: " + "z" * 200
    trailing = "Trailing paragraph: " + "t" * 200 + "."
    raw = f"# Guide\n\n{filler}\n\n# Result\n\n{block}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(chunk.text.rstrip().endswith("# Result") for chunk in chunks)
    assert not any("# Result" in chunk.text and "- option" in chunk.text for chunk in chunks)


def test_non_colon_lead_in_stays_with_quote(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1350 + "."
    lead = (
        "More generally, referring to section 15.4.3.4.5 _Restrictions on generic "
        "declarations_ of the current standard (see draft, page 316)"
    )
    block = "    > Two dummy arguments are distinguishable if they differ in type or kind."
    trailing = "Trailing paragraph: " + "t" * 200 + "."
    raw = f"# Guide\n\n{filler}\n\n{lead}\n\n{block}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(lead in chunk.text and "> Two dummy arguments" in chunk.text for chunk in chunks)
    assert not any(chunk.text.rstrip().endswith(lead) for chunk in chunks)


def test_list_item_tail_stays_with_its_item(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1400 + "."
    dim = "- **dim**\n  : a value shall be in the range from 1 to n, where n is the rank."
    tail = "  If not present the total number of elements of the entire array are returned."
    kind = (
        "- **kind**\n"
        "  : An _integer_ initialization expression indicating the kind parameter of the result."
    )
    trailing = "Trailing paragraph: " + "t" * 500 + "."
    raw = f"# Guide\n\n{filler}\n\n{dim}\n\n{tail}\n\n{kind}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any("- **dim**" in chunk.text and "are returned." in chunk.text for chunk in chunks)
    assert not any("- **kind**" in chunk.text and "are returned." in chunk.text for chunk in chunks)


def test_numbered_section_title_is_not_a_list_block(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1440 + "."
    concluding = (
        "   The author(s) and publisher(s) do not by this License\n"
        "   give permission to use their names for publicity purposes."
    )
    section = "5. COMBINING DOCUMENTS\n\nYou may combine the Document with other documents."
    trailing = "Trailing paragraph: " + "t" * 400 + "."
    raw = f"# Guide\n\n{filler}\n\n{concluding}\n\n{section}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(
        chunk.text.rstrip().endswith("give permission to use their names for publicity purposes.")
        for chunk in chunks
    )
    assert not any(
        "5. COMBINING DOCUMENTS" in chunk.text and "The author(s)" in chunk.text for chunk in chunks
    )


def test_fence_example_stays_with_previous_bullet(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1400 + "."
    first = "- `PRINT` namelist is permitted. This causes an error if `-std=f95` is used."
    fence = "  ```\n  PROGRAM test_print\n    PRINT mynml\n  END PROGRAM test_print\n  ```"
    second = "- Expanded namelist reads are permitted. " + "e" * 110
    trailing = "Trailing paragraph: " + "t" * 500 + "."
    raw = f"# Guide\n\n{filler}\n\n{first}\n\n{fence}\n\n{second}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any(
        "`PRINT` namelist is permitted" in chunk.text and "PROGRAM test_print" in chunk.text
        for chunk in chunks
    )
    assert not any(
        "- Expanded namelist" in chunk.text and "PROGRAM test_print" in chunk.text
        for chunk in chunks
    )


def test_lead_in_containing_list_lines_is_not_moved(tmp_path: Path) -> None:
    filler = "Intro paragraph: " + "x" * 1500 + "."
    lead = "**Options**\n- **first**\n  : one\n- **second**\n  : two"
    block = "- **third**\n  : three"
    trailing = "Trailing paragraph: " + "t" * 500 + "."
    raw = f"# Guide\n\n{filler}\n\n{lead}\n\n{block}\n\n{trailing}\n".encode()

    chunks = _build_chunks(raw, tmp_path)

    _assert_well_formed_chunks(chunks, raw)
    assert any("**Options**" in chunk.text for chunk in chunks)
    assert not any("**Options**" in chunk.text and "- **third**" in chunk.text for chunk in chunks)
