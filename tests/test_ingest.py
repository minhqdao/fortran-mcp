"""Tests for safe documentation ingestion."""

import hashlib
import subprocess
import tarfile
from datetime import UTC, datetime
from io import BytesIO
from pathlib import Path
from typing import Any

import pytest

from fortran_mcp.documents import build_documents
from fortran_mcp.ingest import (
    BELIAVSKY_PACKAGE_URLS_IN_FORTRAN_LANG,
    CODEE_FORTRAN_GUIDELINES,
    GNU_MAKE_MANUAL_PAGES,
    OLD_FORTRAN_IDIOM_CHAPTERS,
    IngestionError,
    download,
    ingest_source,
)
from fortran_mcp.search import _citation_url, build_index, search
from fortran_mcp.sources import Source, load_registry

REGISTRY_PATH = Path(__file__).parents[1] / "docs" / "sources.toml"


def _archive(files: dict[str, bytes]) -> bytes:
    buffer = BytesIO()
    with tarfile.open(fileobj=buffer, mode="w:gz") as archive:
        for name, content in files.items():
            member = tarfile.TarInfo(name)
            member.size = len(content)
            archive.addfile(member, BytesIO(content))
    return buffer.getvalue()


def _source() -> Source:
    return load_registry(REGISTRY_PATH).sources[0]


def _source_by_id(source_id: str) -> Source:
    return next(source for source in load_registry(REGISTRY_PATH).sources if source.id == source_id)


def test_ingestion_stores_text_documents_and_provenance(tmp_path: Path) -> None:
    source = _source()
    readme = b"# fpm\n"
    archive = _archive(
        {
            f"{source.archive_root}/pages/index.md": readme,
            f"{source.archive_root}/pages/image.png": b"not documentation",
            f"{source.archive_root}/src/main.py": b"print('not documentation')\n",
        }
    )
    retrieved_at = datetime(2026, 8, 13, 12, tzinfo=UTC)

    record = ingest_source(
        source,
        tmp_path,
        downloader=lambda _url, _timeout, _limit: archive,
        retrieved_at=retrieved_at,
    )

    assert (tmp_path / "raw/fpm-0.13.0-docs/pages/index.md").read_bytes() == readme
    assert record.archive_sha256 == hashlib.sha256(archive).hexdigest()
    assert record.files[0].sha256 == hashlib.sha256(readme).hexdigest()
    assert (tmp_path / "records/fpm-0.13.0-docs.json").is_file()


def test_ingestion_rejects_an_unapproved_source(tmp_path: Path) -> None:
    source = _source().model_copy(update={"status": "candidate"})

    with pytest.raises(IngestionError, match="not approved"):
        ingest_source(source, tmp_path, downloader=lambda _url, _timeout, _limit: b"")


def test_source_download_wraps_network_errors(monkeypatch: pytest.MonkeyPatch) -> None:
    def offline(*_args: object, **_kwargs: object) -> None:
        raise OSError("offline")

    monkeypatch.setattr("fortran_mcp.ingest.urlopen", offline)

    with pytest.raises(IngestionError, match=r"could not download source.*offline"):
        download("https://example.com/source.tar.gz", 1, 1024)


@pytest.mark.parametrize("declared_size", [None, "2048"])
def test_source_download_enforces_size_limit(
    monkeypatch: pytest.MonkeyPatch, declared_size: str | None
) -> None:
    class Response:
        headers = {} if declared_size is None else {"Content-Length": declared_size}

        def read(self, amount: int) -> bytes:
            return b"x" * amount

        def __enter__(self) -> "Response":
            return self

        def __exit__(self, *_args: object) -> None:
            return None

    monkeypatch.setattr("fortran_mcp.ingest.urlopen", lambda *_args, **_kwargs: Response())

    with pytest.raises(IngestionError, match="download exceeds 1024 bytes"):
        download("https://example.com/source.tar.gz", 1, 1024)


def test_beliavsky_package_ingestion_removes_only_redundant_toc(tmp_path: Path) -> None:
    source = _source_by_id("beliavsky-fortran-packages-list")
    entries = "\n\n".join(
        f"[Package {number}](https://example.com/package-{number}): useful package"
        for number in range(396)
    )
    archive = _archive(
        {
            f"{source.archive_root}/LICENSE": b"MIT\n",
            f"{source.archive_root}/README.md": (
                "### Projects\n\n* [Libraries](#libraries)\n\n## Libraries\n\n" + entries
            ).encode(),
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    markdown = (tmp_path / f"raw/{source.id}/manual/README.md").read_text()
    assert record.converter_version == "builtin beliavsky-packages 1"
    assert "Discovery directory, not an endorsement" in markdown
    assert "* [Libraries](#libraries)" not in markdown
    assert "[Package 395]" in markdown


def test_fortran_lang_package_ingestion_deduplicates_beliavsky_urls(tmp_path: Path) -> None:
    source = _source_by_id("fortran-lang-package-index-additions")
    overlapping = "\n\n".join(
        f"- name: Overlap {number}\n  url: {url}\n  description: duplicate\n  categories: libraries"
        for number, url in enumerate(sorted(BELIAVSKY_PACKAGE_URLS_IN_FORTRAN_LANG))
    )
    additions = "\n\n".join(
        f"- name: Addition {number}\n  github: example/addition-{number}\n"
        "  description: useful addition\n  categories: scientific libraries\n"
        "  tags: discovery"
        for number in range(204)
    )
    archive = _archive(
        {
            f"{source.archive_root}/LICENSE": b"MIT\n",
            f"{source.archive_root}/data/package_index.yml": (
                overlapping + "\n\n" + additions
            ).encode(),
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    markdown = (tmp_path / f"raw/{source.id}/manual/data/package_index.yml").read_text()
    assert record.converter_version == "builtin fortran-lang-package-index 1"
    assert "68 overlaps are omitted" in markdown
    assert "Overlap 0" not in markdown
    assert "[Addition 203](https://github.com/example/addition-203)" in markdown


def test_ingestion_rejects_unsafe_archive_paths(tmp_path: Path) -> None:
    archive = _archive({"../fpm-docs/pages/escape.md": b"escape"})

    with pytest.raises(IngestionError, match="unsafe archive path"):
        ingest_source(
            _source(),
            tmp_path,
            downloader=lambda _url, _timeout, _limit: archive,
        )


def test_ingestion_does_not_overwrite_existing_data(tmp_path: Path) -> None:
    source = _source()
    archive = _archive({f"{source.archive_root}/pages/index.md": b"# fpm\n"})

    def downloader(_url: str, _timeout: int, _limit: int) -> bytes:
        return archive

    ingest_source(source, tmp_path, downloader=downloader)

    with pytest.raises(IngestionError, match="already been ingested"):
        ingest_source(source, tmp_path, downloader=downloader)


_FORTITUDE_GUIDES = ("configuration.md", "faq.md", "installation.md", "linter.md", "settings.md")
_FORTITUDE_RULE = b"""# implicit-typing (C001)
This rule is turned on by default.

## What it does
Checks for implicit typing

## Example

```f90
# not a heading
integer :: x
```
"""
_FORTITUDE_STABLE = "<span title='Rule is stable' style='opacity: 0.6'>✔️</span>"
_FORTITUDE_FIXABLE = "<span title='Automatic fix available'>🛠️</span>"
_FORTITUDE_OFF = "<span title='Rule not on by default'>⏸️</span>"
_FORTITUDE_REMOVED_WRAPPER = "<span style='opacity: 0.5', title='This rule has been removed'>"
_FORTITUDE_REMOVED = "<span title='Rule has been removed'>❌</span>"
_FORTITUDE_INDEX = "\n".join(
    [
        "# Rules",
        "",
        "### Legend",
        "&nbsp;&nbsp;✔️&nbsp;&nbsp; The rule is stable.<br />&nbsp;&nbsp;🛠️&nbsp;&nbsp; Fixable.",
        "",
        "### Correctness (C)",
        "",
        "| Code | Name | Message | |",
        "| ---- | ---- | ------- | ------: |",
        "| C001 | [implicit-typing](rules/implicit-typing.md) | {entity} uses implicit typing"
        f" | {_FORTITUDE_STABLE} {_FORTITUDE_FIXABLE} {_FORTITUDE_OFF} |",
        f"| OB001 | {_FORTITUDE_REMOVED_WRAPPER}[statement-function](rules/statement-function.md)"
        f"</span> | {_FORTITUDE_REMOVED_WRAPPER}obsolete</span>"
        f" | {_FORTITUDE_REMOVED_WRAPPER}{_FORTITUDE_REMOVED}</span> |",
    ]
).encode()


def _fortitude_archive(source: Source, **overrides: bytes) -> bytes:
    files = {
        f"{source.archive_root}/LICENSE": b"MIT\n",
        f"{source.archive_root}/docs/tutorial.md": b"# Excluded tutorial\n",
        f"{source.archive_root}/crates/fortitude_linter/src/rules/mod.rs": b"// excluded\n",
        f"{source.archive_root}/docs/rules.md": _FORTITUDE_INDEX,
        f"{source.archive_root}/docs/rules/implicit-typing.md": _FORTITUDE_RULE,
        **{
            f"{source.archive_root}/docs/{name}": f"# {name}\n\nGuide text for {name}.\n".encode()
            for name in _FORTITUDE_GUIDES
        },
    }
    files.update(
        {f"{source.archive_root}/docs/{name}": content for name, content in overrides.items()}
    )
    return _archive(files)


def test_fortitude_ingestion_emits_one_passage_per_rule_and_pins_citations(tmp_path: Path) -> None:
    source = _source_by_id("fortitude-0.9.2-reference").model_copy(
        update={"expected_document_count": 7}
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: _fortitude_archive(source))

    assert record.converter == "fortitude-rules"
    assert record.converter_version == "builtin fortitude-rules 1"
    raw = tmp_path / f"raw/{source.id}"
    # Upstream bytes stay in the record; only converted pages under manual/ become documents.
    assert (raw / "docs/rules/implicit-typing.md").read_bytes() == _FORTITUDE_RULE
    assert (raw / "manual/linter.md").read_bytes() == (raw / "docs/linter.md").read_bytes()
    assert not (raw / "docs/tutorial.md").exists()
    rule_md = (raw / "manual/rules/implicit-typing.md").read_text(encoding="utf-8")
    assert rule_md.startswith("# implicit-typing (C001)\n")
    assert "**What it does**\nChecks for implicit typing" in rule_md
    assert "# not a heading" in rule_md
    assert "\n## " not in rule_md
    index_md = (raw / "manual/rules.md").read_text(encoding="utf-8")
    assert "| Code | Name | Message | Status |" in index_md
    assert "| C001 | implicit-typing | {entity} uses implicit typing | stable fixable |" in index_md
    assert "| OB001 | statement-function | obsolete | removed |" in index_md
    assert "## Correctness (C)" in index_md
    assert "<span" not in index_md
    assert "&nbsp;" not in index_md

    chunks = build_documents(source.id, tmp_path)

    assert {chunk.path for chunk in chunks} == {
        "manual/rules.md",
        "manual/rules/implicit-typing.md",
        *{f"manual/{name}" for name in _FORTITUDE_GUIDES},
    }
    rule_chunks = [chunk for chunk in chunks if chunk.path.endswith("implicit-typing.md")]
    assert len(rule_chunks) == 1
    assert rule_chunks[0].headings == ("implicit-typing (C001)",)
    assert str(_citation_url(source, "manual/rules/implicit-typing.md")) == (
        f"https://github.com/PlasmaFAIR/fortitude/blob/{source.revision}/docs/rules/implicit-typing.md"
    )
    assert str(_citation_url(source, "manual/settings.md")) == (
        f"https://github.com/PlasmaFAIR/fortitude/blob/{source.revision}/docs/settings.md"
    )


@pytest.mark.parametrize(
    ("rule", "match"),
    [
        (b"This rule has no title\n", "lacks a title"),
        (b"# first (C001)\n# second (C002)\n", "second title"),
    ],
)
def test_fortitude_ingestion_rejects_malformed_rule_pages(
    tmp_path: Path, rule: bytes, match: str
) -> None:
    source = _source_by_id("fortitude-0.9.2-reference")

    with pytest.raises(IngestionError, match=match):
        ingest_source(
            source,
            tmp_path,
            downloader=lambda *_args: _fortitude_archive(
                source, **{"rules/implicit-typing.md": rule}
            ),
        )


@pytest.mark.parametrize(
    ("row", "match"),
    [
        (
            "| C001 | implicit-typing | message "
            "| <span title='Rule is brand new'>✔️</span> |".encode(),
            "unknown fortitude rule span",
        ),
        (
            b"| C001 | implicit-typing | message | <span title='Rule is stable'>text</span> |",
            "status span wraps text",
        ),
        (b"| C001 | implicit-typing | message | <b>bold</b> |", "unconverted markup"),
    ],
)
def test_fortitude_ingestion_rejects_unknown_index_markup(
    tmp_path: Path, row: bytes, match: str
) -> None:
    source = _source_by_id("fortitude-0.9.2-reference")

    with pytest.raises(IngestionError, match=match):
        ingest_source(
            source,
            tmp_path,
            downloader=lambda *_args: _fortitude_archive(
                source, **{"rules.md": _FORTITUDE_INDEX.replace(b"| OB001 |", row + b"\n| OB001 |")}
            ),
        )


def test_codee_ingestion_keeps_only_selected_fortran_material(tmp_path: Path) -> None:
    source = _source_by_id("codee-open-catalog-fortran-subset")
    page = b"""# Guideline

Shared [glossary](../../Glossary/Vectorization.md).

#### C

```c
int main(void) {}
```

#### Fortran

```fortran
program demo
end program demo
```

[Examples](https://github.com/codee-com/open-catalog/tree/main/Checks/PWR022/)
"""
    archive = _archive(
        {
            f"{source.archive_root}/Checks/{guideline}/README.md": page
            for guideline in CODEE_FORTRAN_GUIDELINES
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / "raw" / source.id / "manual/Checks/PWR022/README.md"
    content = generated.read_text(encoding="utf-8")
    assert record.converter == "codee-fortran-subset"
    assert record.converter_version == "builtin codee-fortran-subset 1"
    assert sum(file.path.startswith("manual/") for file in record.files) == 5
    assert "Fortran MCP modification notice" in content
    assert "int main" not in content
    assert "program demo" in content
    assert (
        "https://github.com/codee-com/open-catalog/blob/"
        f"{source.revision}/Glossary/Vectorization.md"
    ) in content
    assert f"/tree/{source.revision}/Checks/PWR022/" in content


def test_old_fortran_idioms_ingestion_converts_reviewed_chapters(tmp_path: Path) -> None:
    source = _source_by_id("old-fortran-programming-idioms")
    chapter = b"""\\section{Legacy feature}

Use \\verb+COMMON+ and its \\emph{modern alternative} \\cite{Example}.

\\begin{verbatim}
      COMMON /STATE/ VALUE
     & CONTINUATION
\\end{verbatim}
"""
    memory_chapter = (
        chapter
        + b"""
\\subsection{Initialising variables in COMMON blocks: BLOCK DATA}
Redundant guidance.
\\subsection{Work arrays}
Retained guidance.
"""
    )
    archive = _archive(
        {
            f"{source.archive_root}/src/{filename}": (
                memory_chapter if filename == "old_memory_management.tex" else chapter
            )
            for filename in OLD_FORTRAN_IDIOM_CHAPTERS
        }
        | {
            f"{source.archive_root}/LICENSE": b"MIT\n",
            f"{source.archive_root}/src/old_idioms.bib": b"""@Electronic{Example,
  url = {https://example.com/reference},
}
""",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / "raw" / source.id / "manual/src/old_source_form.tex"
    content = generated.read_text(encoding="utf-8")
    assert record.converter == "old-fortran-idioms-latex"
    assert record.converter_version == "builtin old-fortran-idioms-latex 1"
    assert sum(file.path.startswith("manual/") for file in record.files) == 9
    assert content.startswith("# Legacy feature\n")
    assert "community-authored guidance" in content
    assert "`COMMON`" in content
    assert "*modern alternative*" in content
    assert "[Example](https://example.com/reference)" in content
    assert "```fortran" in content
    assert "     & CONTINUATION" in content
    memory = (tmp_path / "raw" / source.id / "manual/src/old_memory_management.tex").read_text(
        encoding="utf-8"
    )
    assert "Redundant guidance" not in memory
    assert "Retained guidance" in memory


def test_prima_ingestion_keeps_only_modernization_method(tmp_path: Path) -> None:
    source = _source_by_id("prima-modernization-case-study")
    readme = b"""# PRIMA

PRIMA aims to provide a faithful modern implementation.

There do exist translations.

### How

The mission of PRIMA is nontrivial. Test after every tiny modification.

[The tests](./tests.md) are **automated** by CI.

### Current status

Project-specific status.
"""
    archive = _archive(
        {
            f"{source.archive_root}/README.md": readme,
            f"{source.archive_root}/LICENCE.txt": b"BSD-3-Clause\n",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / "raw" / source.id / "manual/README.md"
    content = generated.read_text(encoding="utf-8")
    assert record.converter == "prima-modernization-subset"
    assert record.converter_version == "builtin prima-modernization-subset 1"
    assert "faithful modern implementation" in content
    assert "every tiny modification" in content
    assert "Project-specific status" not in content


def test_texinfo_ingestion_records_generated_pages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = (
        load_registry(REGISTRY_PATH).sources[2].model_copy(update={"expected_document_count": 1})
    )
    archive = _archive(
        {f"{source.archive_root}/{path}": b"@c fixture\n" for path in source.include_paths}
    )
    monkeypatch.setattr("fortran_mcp.ingest.shutil.which", lambda _name: "/usr/bin/makeinfo")

    def fake_run(command: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        if "--version" in command:
            return subprocess.CompletedProcess(command, 0, "texi2any (GNU texinfo) 7.3\n", "")
        output_argument = next(item for item in command if item.startswith("--output="))
        html_dir = Path(output_argument.removeprefix("--output="))
        html_dir.mkdir()
        (html_dir / "index.html").write_text(
            "<html><body><h1>GNU Fortran</h1><p>Compiler manual.</p></body></html>"
        )
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr("fortran_mcp.ingest.subprocess.run", fake_run)

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/index.md"
    assert record.schema_version == 2
    assert record.converter == "texinfo"
    assert record.converter_version == "texi2any (GNU texinfo) 7.3"
    assert generated.read_text().startswith("# GNU Fortran")


def test_cmake_rst_ingestion_expands_includes_and_generates_markdown(tmp_path: Path) -> None:
    source = (
        load_registry(REGISTRY_PATH)
        .sources[3]
        .model_copy(
            update={
                "include_paths": (
                    "Modules/CheckFortranSourceCompiles.cmake",
                    "Help/module/include/CMAKE_REQUIRED_FLAGS.rst",
                ),
                "expected_document_count": 1,
            }
        )
    )
    archive = _archive(
        {
            f"{source.archive_root}/Modules/CheckFortranSourceCompiles.cmake": b"""
#[==[.rst:
CheckFortranSourceCompiles
--------------------------

.. command:: check_fortran_source_compiles

  Use :variable:`CMAKE_REQUIRED_FLAGS`:

  .. include:: /module/include/CMAKE_REQUIRED_FLAGS.rst

  .. code-block:: cmake

    check_fortran_source_compiles(\"program main\\nend\" WORKS)
#]==]
""",
            f"{source.archive_root}/Help/module/include/CMAKE_REQUIRED_FLAGS.rst": b"""
``CMAKE_REQUIRED_FLAGS``
  Compiler flags used by the check.
""",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/module/CheckFortranSourceCompiles.md"
    markdown = generated.read_text()
    assert record.converter == "cmake-rst"
    assert record.converter_version == "builtin cmake-rst 1"
    assert markdown.startswith("# CheckFortranSourceCompiles")
    assert "### `check_fortran_source_compiles`" in markdown
    assert "`CMAKE_REQUIRED_FLAGS`" in markdown
    assert "```cmake" in markdown


def test_fortran_lang_intrinsics_are_grouped_without_tiny_heading_chunks(tmp_path: Path) -> None:
    source = (
        load_registry(REGISTRY_PATH).sources[4].model_copy(update={"expected_document_count": 2})
    )
    archive = _archive(
        {
            f"{source.archive_root}/data/intrinsics.yml": b'numeric:\n  - "ABS"\n',
            f"{source.archive_root}/source/learn/intrinsics/index.md": b"# Intrinsics\n",
            f"{source.archive_root}/source/learn/intrinsics/_pages/ABS.md": b"""
(abs)=
## abs

### **Name**

Absolute value.

### **Synopsis**

```fortran
result = abs(a)
```
""",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/learn/intrinsics/numeric/index.md"
    markdown = generated.read_text()
    assert record.converter == "fortran-lang-markdown"
    assert markdown.startswith("# Numeric Fortran intrinsics\n\n## abs")
    assert "**Name**" in markdown
    assert "### **Name**" not in markdown


def test_ingestion_rejects_unexpected_document_count(tmp_path: Path) -> None:
    source = _source().model_copy(update={"expected_document_count": 2})
    archive = _archive({f"{source.archive_root}/pages/index.md": b"# fpm\n"})

    with pytest.raises(IngestionError, match="expected 2 document files; found 1"):
        ingest_source(source, tmp_path, downloader=lambda *_args: archive)


def test_numpy_f2py_ingestion_embeds_literal_examples(tmp_path: Path) -> None:
    source = _source_by_id("numpy-2.5.2-f2py-docs").model_copy(
        update={"expected_document_count": 1}
    )
    archive = _archive(
        {
            f"{source.archive_root}/doc/source/f2py/f2py-examples.rst": b"""F2PY examples
=============

.. literalinclude:: ./code/add.f
   :language: fortran
""",
            f"{source.archive_root}/doc/source/f2py/code/add.f": b"""      subroutine add(a, b, c)
      c = a + b
      end
""",
            f"{source.archive_root}/numpy/f2py/tests/util.py": b"# fixture\n",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/f2py-examples.md"
    markdown = generated.read_text()
    assert record.converter == "numpy-f2py-rst"
    assert record.converter_version == "builtin numpy-f2py-rst 1"
    assert markdown.startswith("# F2PY examples")
    assert "```fortran" in markdown
    assert "subroutine add(a, b, c)" in markdown
    assert "literalinclude" not in markdown


def test_fypp_ingestion_generates_citation_ready_markdown(tmp_path: Path) -> None:
    source = _source_by_id("fypp-3.2-manual")
    archive = _archive(
        {
            f"{source.archive_root}/docs/fypp.rst": b"""Fypp
****

Running
========

Invoke Fypp::

  fypp source.fpp source.f90

Line folding
============

.. warning::

  Do not put inline Fortran comments in generated macros.
""",
            f"{source.archive_root}/LICENSE.txt": b"BSD-2-Clause fixture\n",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/fypp.rst"
    markdown = generated.read_text()
    assert record.converter == "fypp-rst"
    assert record.converter_version == "builtin fypp-rst 1"
    assert markdown.startswith("# Fypp")
    assert "## Running" in markdown
    assert "```text\nfypp source.fpp source.f90\n```" in markdown
    assert "**Warning:**" in markdown
    assert str(_citation_url(source, "manual/fypp.rst")) == (
        f"https://github.com/aradi/fypp/blob/{source.revision}/docs/fypp.rst"
    )


def test_stdlib_ingestion_expands_examples_and_groups_procedures(tmp_path: Path) -> None:

    base = _source_by_id("stdlib-0.8.1-docs")
    source = base.model_copy(
        update={
            "include_paths": ("doc/specs/**", "example/**"),
            "expected_document_count": 3,
        }
    )
    strings_md = b"""---
title: strings
---

# The `stdlib_strings` module

[TOC]

## Procedures and methods provided

<!-- ---------------- -->

### `starts_with` - check prefix

#### Description

Check if a string starts with a substring.

#### Status

Experimental

#### Syntax

`res = ` [[stdlib_strings(module):starts_with(interface)]] ` (string, substring)`

#### Class.

Elemental function.

#### Example

```fortran
{!example/strings/example_starts_with.f90!}
```

#### Performance benchmarks

| Method | Time (s) |
|---|---|
| starts_with | 0.001234 |

### `stable_proc`

#### Status

Stable

#### Description

A stable procedure.

#### Licensing

Algorithm adapted under the MIT license with special attribution.
"""
    constants_md = b"""---
title: constants
---

[TOC]

## Introduction

Constants from `stdlib_constants`.

## `to_real` - convert value

### Description

Convert to real.
"""
    linalg_md = b"""# The `stdlib_linalg` module

## `svd` - singular values

### Description

Compute singular values.

### Example

```fortran
{!example/linalg/example_svd.f90!}
```
"""
    example_f90 = b"""program example_starts_with
  use stdlib_strings, only: starts_with
  print *, starts_with("pattern", "pat")
end program example_starts_with
"""
    archive = _archive(
        {
            f"{source.archive_root}/doc/specs/stdlib_strings.md": strings_md,
            f"{source.archive_root}/doc/specs/stdlib_constants.md": constants_md,
            f"{source.archive_root}/doc/specs/stdlib_linalg.md": linalg_md,
            f"{source.archive_root}/doc/License.md": b"{!LICENSE!}\n",
            f"{source.archive_root}/example/strings/example_starts_with.f90": example_f90,
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    assert record.converter == "stdlib-specs"
    assert record.converter_version == "builtin stdlib-specs 2"
    assert record.schema_version == 2
    assert not (tmp_path / f"raw/{source.id}/doc/License.md").exists()

    md = (tmp_path / f"raw/{source.id}/manual/specs/stdlib_strings.md").read_text(encoding="utf-8")
    assert "{!" not in md
    assert "[TOC]" not in md
    assert "[[" not in md
    assert "0.001234" not in md
    assert "**Status:** Experimental" in md
    assert "**Status:** Stable" in md
    assert "`res = starts_with (string, substring)`" in md
    assert 'print *, starts_with("pattern", "pat")' in md
    assert "## Licensing and attributions" in md
    assert "special attribution" in md

    const_md = (tmp_path / f"raw/{source.id}/manual/specs/stdlib_constants.md").read_text(
        encoding="utf-8"
    )
    assert const_md.startswith("# The `stdlib_constants` module\n")
    linalg_md_out = (tmp_path / f"raw/{source.id}/manual/specs/stdlib_linalg.md").read_text(
        encoding="utf-8"
    )
    assert "example_svd.f90 omitted" in linalg_md_out

    assert str(_citation_url(source, "manual/specs/stdlib_strings.md")) == (
        f"https://github.com/fortran-lang/stdlib/blob/{source.revision}/doc/specs/stdlib_strings.md"
    )

    chunks = build_documents(source.id, tmp_path)
    proc_chunks = [
        c
        for c in chunks
        if c.path.endswith("stdlib_strings.md") and "`starts_with`" in c.headings[-1]
    ]
    assert proc_chunks
    assert any(
        'starts_with("pattern", "pat")' in c.text and "`res = starts_with" in c.text
        for c in proc_chunks
    )
    assert all("special attribution" not in c.text for c in proc_chunks)
    lic_chunks = [c for c in chunks if "special attribution" in c.text]
    assert lic_chunks
    assert all("Licensing and attributions" in c.headings for c in lic_chunks)

    index = tmp_path / "core.db"
    build_index(tmp_path, index)
    result = search("starts_with substring", limit=1, source_id=source.id, index_path=index)[0]
    assert "**Status:** Experimental" in result.text
    assert "Check if a string starts with a substring." in result.text
    stable = search("stable_proc", limit=1, source_id=source.id, index_path=index)[0]
    assert "**Status:** Stable" in stable.text
    assert "Experimental" not in stable.text


@pytest.mark.parametrize(
    ("directive", "match"),
    [
        ("{!example/strings/missing.f90!}", "stdlib include target missing"),
        ("{!LICENSE!}", "unexpected non-example stdlib include"),
        ("{!example/../doc/specs/stdlib_strings.md!}", "escapes example directory"),
    ],
)
def test_stdlib_ingestion_rejects_bad_includes(tmp_path: Path, directive: str, match: str) -> None:
    base = _source_by_id("stdlib-0.8.1-docs")
    source = base.model_copy(
        update={"include_paths": ("doc/specs/**",), "expected_document_count": 1}
    )
    spec = f"# The `stdlib_strings` module\n\n## `x`\n\n```fortran\n{directive}\n```\n".encode()
    archive = _archive({f"{source.archive_root}/doc/specs/stdlib_strings.md": spec})

    with pytest.raises(IngestionError, match=match):
        ingest_source(source, tmp_path, downloader=lambda *_args: archive)


def test_stdlib_ingestion_strips_document_end_front_matter(tmp_path: Path) -> None:
    base = _source_by_id("stdlib-0.8.1-docs")
    source = base.model_copy(
        update={"include_paths": ("doc/specs/**",), "expected_document_count": 1}
    )
    spec = (
        b"---\ntitle: terminal colors\n...\n\n"
        b"# The `stdlib_ansi` module\n\n## Introduction\n\nTerminal colors.\n"
    )
    archive = _archive({f"{source.archive_root}/doc/specs/stdlib_ansi.md": spec})

    ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    md = (tmp_path / f"raw/{source.id}/manual/specs/stdlib_ansi.md").read_text(encoding="utf-8")
    assert md.startswith("# The `stdlib_ansi` module\n")
    assert "title:" not in md
    assert md.count("# The `stdlib_ansi` module") == 1


def test_openmpi_ingestion_labels_modern_and_legacy_fortran_syntax(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _source_by_id("openmpi-5.0.10-fortran-reference").model_copy(
        update={"expected_document_count": 3}
    )
    monkeypatch.setattr("fortran_mcp.ingest.OPEN_MPI_FORTRAN_ROUTINES", ("MPI_Send",))
    archive = _archive(
        {
            f"{source.archive_root}/LICENSE": b"BSD fixture\n",
            f"{source.archive_root}/docs/man-openmpi/man3/MPI_Send.3.rst": b"""MPI_Send
========

C Syntax
^^^^^^^^

.. code-block:: c

   int MPI_Send(void);

Fortran Syntax
^^^^^^^^^^^^^^

.. code-block:: fortran

   USE MPI

Fortran 2008 Syntax
^^^^^^^^^^^^^^^^^^^

.. code-block:: fortran

   USE mpi_f08
   CALL MPI_Send(buffer, 1, MPI_INTEGER, 1, 0, MPI_COMM_WORLD)

DESCRIPTION
-----------

Performs a blocking send.

.. code-block:: c

   MPI_Send(buffer, 1, MPI_INT, 1, 0, MPI_COMM_WORLD);
""",
            f"{source.archive_root}/examples/hello_usempif08.f90": b"use mpi_f08\n",
            f"{source.archive_root}/examples/ring_usempif08.f90": b"use mpi_f08\n",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/MPI_Send.3.md"
    markdown = generated.read_text()
    assert record.converter == "openmpi-fortran-rst"
    assert record.converter_version == "builtin openmpi-fortran-rst 3"
    assert "USE mpi_f08" in markdown
    assert "Recommended Fortran Syntax (mpi_f08)" in markdown
    assert "Legacy Fortran Syntax (use mpi or mpif.h)" in markdown
    assert "USE MPI" in markdown
    assert "Performs a blocking send" in markdown
    assert "int MPI_Send" not in markdown
    assert "MPI_Send(buffer, 1, MPI_INT," not in markdown
    assert (tmp_path / f"raw/{source.id}/manual/hello_usempif08.f90").is_file()
    assert (tmp_path / f"raw/{source.id}/manual/ring_usempif08.f90").is_file()
    assert str(_citation_url(source, "manual/hello_usempif08.f90")) == (
        f"https://github.com/open-mpi/ompi/blob/{source.revision}/examples/hello_usempif08.f90"
    )
    assert str(_citation_url(source, "manual/ring_usempif08.f90")) == (
        f"https://github.com/open-mpi/ompi/blob/{source.revision}/examples/ring_usempif08.f90"
    )


def test_openmpi_ingestion_expands_shared_routine_body(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _source_by_id("openmpi-5.0.10-fortran-reference").model_copy(
        update={"expected_document_count": 3}
    )
    monkeypatch.setattr("fortran_mcp.ingest.OPEN_MPI_FORTRAN_ROUTINES", ("MPI_Ibcast",))
    archive = _archive(
        {
            f"{source.archive_root}/LICENSE": b"BSD fixture\n",
            f"{source.archive_root}/docs/man-openmpi/man3/MPI_Ibcast.3.rst": b"""MPI_Ibcast
===========
    .. include_body

.. include:: ../man3/MPI_Bcast.3.rst
    :start-after: .. include_body
""",
            f"{source.archive_root}/docs/man-openmpi/man3/MPI_Bcast.3.rst": b"""MPI_Bcast
=========

.. include_body

MPI_Bcast and MPI_Ibcast broadcast a message.

Fortran Syntax
^^^^^^^^^^^^^^

.. code-block:: fortran

   USE MPI
   CALL MPI_IBCAST(BUFFER, COUNT, DATATYPE, ROOT, COMM, REQUEST, IERROR)

Fortran 2008 Syntax
^^^^^^^^^^^^^^^^^^^

.. code-block:: fortran

   USE mpi_f08
   CALL MPI_Ibcast(buffer, count, datatype, root, comm, request, ierror)
""",
            f"{source.archive_root}/examples/hello_usempif08.f90": b"use mpi_f08\n",
            f"{source.archive_root}/examples/ring_usempif08.f90": b"use mpi_f08\n",
        }
    )

    ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    markdown = (tmp_path / f"raw/{source.id}/manual/MPI_Ibcast.3.md").read_text()
    assert markdown.startswith("# MPI_Ibcast")
    assert "broadcast a message" in markdown
    assert "USE MPI" in markdown
    assert "USE mpi_f08" in markdown
    assert "include::" not in markdown


def test_openmp_ingestion_keeps_explanations_and_fortran_examples(tmp_path: Path) -> None:
    source = _source_by_id("openmp-6.0.1-fortran-examples").model_copy(
        update={"expected_document_count": 1}
    )
    archive = _archive(
        {
            f"{source.archive_root}/parallel/collapse.tex": b"""
\\section{\\kcode{collapse} Clause}

The loops are combined into one iteration space.

\\cexample[3.0]{collapse}{1}
\\ffreeexample[3.0]{collapse}{1}
""",
            f"{source.archive_root}/parallel/sources/collapse.1.f90": b"""! @@name: collapse.1
! @@type: F-free
program collapse
  !$omp parallel do collapse(2)
end program collapse
""",
            f"{source.archive_root}/omp_copyright.txt": b"OpenMP notice\n",
        }
    )

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/parallel/collapse.tex"
    markdown = generated.read_text()
    assert record.converter == "openmp-examples"
    assert record.converter_version == "builtin openmp-examples 1"
    assert markdown.startswith("# `collapse` Clause")
    assert "The loops are combined" in markdown
    assert "```fortran" in markdown
    assert "!$omp parallel do collapse(2)" in markdown
    assert "cexample" not in markdown


def test_gnu_make_ingestion_selects_reviewed_manual_pages(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    source = _source_by_id("gnu-make-4.4.1-build-reference")
    archive = _archive(
        {f"{source.archive_root}/{path}": b"@c fixture\n" for path in source.include_paths}
    )
    monkeypatch.setattr("fortran_mcp.ingest.shutil.which", lambda _name: "/usr/bin/makeinfo")

    def fake_run(command: list[str], **_kwargs: Any) -> subprocess.CompletedProcess[str]:
        if "--version" in command:
            return subprocess.CompletedProcess(command, 0, "texi2any (GNU texinfo) 7.3\n", "")
        output_argument = next(item for item in command if item.startswith("--output="))
        html_dir = Path(output_argument.removeprefix("--output="))
        html_dir.mkdir()
        for page in GNU_MAKE_MANUAL_PAGES:
            (html_dir / f"{page}.html").write_text(
                f"<html><body><h1>{page}</h1><p>GNU Make reference.</p></body></html>"
            )
        return subprocess.CompletedProcess(command, 0, "", "")

    monkeypatch.setattr("fortran_mcp.ingest.subprocess.run", fake_run)

    record = ingest_source(source, tmp_path, downloader=lambda *_args: archive)

    generated = tmp_path / f"raw/{source.id}/manual/Automatic-Variables.md"
    assert generated.read_text().startswith("# Automatic-Variables")
    assert record.converter == "gnu-make-texinfo"
    assert record.converter_version == "texi2any (GNU texinfo) 7.3; curated pages 1"
    assert (tmp_path / f"raw/{source.id}/FORTRAN-MCP-MODIFICATION-NOTICE.txt").is_file()
