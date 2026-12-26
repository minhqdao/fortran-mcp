"""Tests for documentation source metadata validation."""

from pathlib import Path

import pytest
from pydantic import ValidationError

from fortran_mcp.sources import CitationLocation, SourceRegistry, load_registry

REGISTRY_PATH = Path(__file__).parents[1] / "docs" / "sources.toml"


def test_project_registry_is_valid() -> None:
    registry = load_registry(REGISTRY_PATH)

    assert registry.schema_version == 1
    assert len(registry.sources) == 25
    # Spot-check key properties of specific sources by ID, not by position.
    fpm = registry.get("fpm-0.13.0-docs")
    assert fpm.excluded_document_paths == ("pages/conf.py",)
    gfortran = registry.get("gfortran-16.2.0-manual")
    assert gfortran.expected_document_count == 485
    assert gfortran.excluded_document_paths == ("manual/Keyword-Index.md",)
    cmake = registry.get("cmake-4.4.0-fortran-docs")
    assert cmake.expected_document_count == 35
    registry.get("fortran-lang-intrinsics-reference")
    registry.get("gnu-make-4.4.1-build-reference")
    fypp = registry.get("fypp-3.2-manual")
    assert fypp.expected_document_count == 1
    assert fypp.citation_format == "source"
    assert str(fypp.citation_base_url) == (
        f"https://github.com/aradi/fypp/blob/{fypp.revision}/docs"
    )
    openmpi = registry.get("openmpi-5.0.10-fortran-reference")
    assert openmpi.expected_document_count == 72
    assert {override.path for override in openmpi.citation_overrides} == {
        "manual/hello_usempif08.f90",
        "manual/ring_usempif08.f90",
    }
    fortitude = registry.get("fortitude-0.9.2-reference")
    assert fortitude.expected_document_count == 111
    assert fortitude.converter == "fortitude-rules"
    assert fortitude.document_paths == ("manual/**",)
    assert fortitude.published_path_prefix == "manual"
    assert fortitude.citation_format == "source"
    assert str(fortitude.citation_base_url) == (
        f"https://github.com/PlasmaFAIR/fortitude/blob/{fortitude.revision}/docs"
    )
    codee = registry.get("codee-open-catalog-fortran-subset")
    assert codee.expected_document_count == 5
    idioms = registry.get("old-fortran-programming-idioms")
    assert idioms.expected_document_count == 9
    prima = registry.get("prima-modernization-case-study")
    assert prima.expected_document_count == 1
    registry.get("beliavsky-fortran-packages-list")
    registry.get("fortran-lang-package-index-additions")
    flang = registry.get("llvm-flang-23.1.8-docs")
    assert flang.compilers == ("flang",)
    assert flang.expected_document_count == 19
    assert len(flang.excluded_document_paths) == 7
    assert "flang/docs/ReleaseNotes.md" in flang.excluded_document_paths
    assert "flang/docs/index.md" in flang.excluded_document_paths
    lfortran = registry.get("lfortran-0.71.0-docs")
    assert lfortran.compilers == ("lfortran",)
    assert lfortran.expected_document_count == 6
    assert lfortran.excluded_document_paths == ("doc/src/progress.md",)
    assert lfortran.citation_format == "source"
    assert lfortran.published_path_prefix == "doc"
    assert "doc/man/lfortran.md" in lfortran.document_paths
    stdlib = registry.get("stdlib-0.8.1-docs")
    assert stdlib.converter == "stdlib-specs"
    assert stdlib.published_path_prefix == "manual"
    assert stdlib.document_paths == ("manual/**",)
    assert stdlib.expected_document_count == 38
    assert stdlib.citation_format == "source"
    assert "doc/**" not in stdlib.include_paths
    assert "doc/specs/**" in stdlib.include_paths
    assert "example/linalg/example_svd.f90" not in stdlib.include_paths


def test_registry_get_missing_id_raises_keyerror() -> None:
    registry = load_registry(REGISTRY_PATH)

    with pytest.raises(KeyError, match="nonexistent-source"):
        registry.get("nonexistent-source")


def test_packaged_registry_is_available() -> None:
    assert load_registry().sources


def test_registry_rejects_duplicate_source_ids() -> None:
    source = load_registry(REGISTRY_PATH).sources[0].model_dump(mode="json")

    with pytest.raises(ValidationError, match="source IDs must be unique"):
        SourceRegistry.model_validate({"schema_version": 1, "sources": [source, source]})


def test_citation_requires_a_location() -> None:
    with pytest.raises(ValidationError, match="citation requires"):
        CitationLocation()


@pytest.mark.parametrize(
    "paths",
    [
        ("manual/example.f90", "manual/example.f90"),
        ("./manual/example.f90",),
        ("manual//example.f90",),
        ("manual\\example.f90",),
        ("/manual/example.f90",),
        ("manual/../example.f90",),
    ],
)
def test_citation_overrides_reject_non_canonical_or_duplicate_paths(paths: tuple[str, ...]) -> None:
    source = load_registry(REGISTRY_PATH).get("openmpi-5.0.10-fortran-reference")
    data = source.model_dump(mode="json")
    data["citation_overrides"] = [
        {"path": path, "url": "https://example.com/source.f90"} for path in paths
    ]

    with pytest.raises(ValidationError):
        type(source).model_validate(data)
