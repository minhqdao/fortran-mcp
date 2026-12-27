"""Normalize ingested documents into deterministic, citation-ready chunks."""

import argparse
import gc
import hashlib
import json
import re
import tempfile
import time
from collections.abc import Callable, Iterator, Sequence
from pathlib import Path
from posixpath import normpath
from typing import NamedTuple, Self

from pydantic import Field, model_validator

from fortran_mcp.config import data_directory
from fortran_mcp.ingest import IngestionError
from fortran_mcp.sources import IngestionRecord, StrictModel, load_registry

MAX_CHUNK_CHARS = 1_600
MIN_TRAILING_CHARS = 400
OUTSIDE_BREAK_MIN_RATIO = 0.6
# A quote, list, or table separated from the paragraph that introduces it loses its subject.
LEAD_IN_MAX_CHARS = 300
DEPENDENT_BLOCK = re.compile(r"^\s*(?:>|[-*+]\s|\d+[.)]\s|\|)")
NUMBERED_BLOCK = re.compile(r"^\s*\d+[.)]\s")
# A short numbered line followed by a blank is a section title, not a list item.
NUMBERED_HEADING_MAX_CHARS = 60
HEADING = re.compile(r"^(#{1,6})\s+(.+?)(?:\s+#+)?$")
FENCE_LINE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")
ANNOTATION_INFO = re.compile(r"\[\d*\]")
LITERAL_INCLUDE = re.compile(r"^```\{literalinclude\}\s+(.+?)\s*$")
HTML_COMMENT = re.compile(r"<!--.*?-->", re.DOTALL)
INLINE_SECTION_TITLES = frozenset(
    {
        "argument",
        "arguments",
        "class",
        "input parameter",
        "input parameters",
        "input/output parameter",
        "input/output parameters",
        "output parameter",
        "output parameters",
        "result",
        "result value",
        "return value",
        "status",
    }
)


class DocumentChunk(StrictModel):
    """A stable piece of source text with citation coordinates."""

    id: str = Field(pattern=r"^[0-9a-f]{32}$")
    source_id: str
    revision: str
    path: str
    headings: tuple[str, ...]
    included_paths: tuple[str, ...] = ()
    line_start: int = Field(ge=1)
    line_end: int = Field(ge=1)
    text: str = Field(min_length=1)
    sha256: str = Field(pattern=r"^[0-9a-f]{64}$")

    @model_validator(mode="after")
    def line_range_is_ordered(self) -> Self:
        if self.line_end < self.line_start:
            raise ValueError("line_end must not precede line_start")
        return self


class DocumentBuildError(RuntimeError):
    """Raised when ingested documents cannot be built safely."""


class Fence(NamedTuple):
    """Open Markdown fence marker and its stripped opening line."""

    char: str
    length: int
    line: str


class _FenceLayout(NamedTuple):
    """Per-line fence context and indivisible literal-include spans."""

    before: list[Fence | None]
    after: list[Fence | None]
    outside_blank: list[bool]
    inside_blank: list[bool]
    in_atomic: list[bool]
    span_end: list[int]


def _content_start(lines: list[str]) -> int:
    if not lines or lines[0].strip() != "---":
        return 0
    for index in range(1, len(lines)):
        if lines[index].strip() == "---":
            return index + 1
    return 0


def _has_substantive_body(lines: list[str]) -> bool:
    """Return whether a section contains more than headings, comments, and whitespace."""
    without_comments = HTML_COMMENT.sub("", "\n".join(lines))
    return any(
        line.strip() and HEADING.match(line) is None for line in without_comments.splitlines()
    )


def _advance_fence(open_fence: Fence | None, line: str) -> Fence | None:
    """Advance CommonMark fenced-code state on one line (fences never nest)."""
    match = FENCE_LINE.match(line)
    if match is None:
        return open_fence
    marker, info_raw = match.group(1), match.group(2)
    info = info_raw.strip()
    char, length = marker[0], len(marker)
    if open_fence is not None:
        if char == open_fence.char and length >= open_fence.length and not info:
            return None
        return open_fence
    if char == "`" and "`" in info_raw:
        return None
    return Fence(char, length, line.strip())


def _advance_layout_fence(open_fence: Fence | None, line: str) -> Fence | None:
    """Track real openers/closers while ignoring trailing } or [n] closers as openers."""
    match = FENCE_LINE.match(line.lstrip())
    if match is None:
        return open_fence
    marker, info_raw = match.group(1), match.group(2)
    info = info_raw.strip()
    char, length = marker[0], len(marker)
    if open_fence is not None:
        annotation_close = info == "}" or ANNOTATION_INFO.fullmatch(info) is not None
        if (
            char == open_fence.char
            and length >= open_fence.length
            and (not info or annotation_close)
        ):
            return None
        return open_fence
    if info and info[0] in "}]":
        return None
    return Fence(char, length, line.strip())


def _is_literal_include_closer(line: str) -> bool:
    return line.lstrip().startswith("```")


def _literal_include_end(lines: list[str], start: int) -> int:
    """Return the exclusive end index of a literal-include block starting at start."""
    index = start + 1
    while index < len(lines) and not _is_literal_include_closer(lines[index]):
        index += 1
    if index < len(lines):
        index += 1
    return index


def _sections(lines: list[str], layout: _FenceLayout) -> Iterator[tuple[tuple[str, ...], int, int]]:
    start = _content_start(lines)
    section_start = start
    headings: list[str] = []
    section_headings: tuple[str, ...] = ()

    for index in range(start, len(lines)):
        match = (
            None
            if layout.before[index] is not None or layout.in_atomic[index]
            else HEADING.match(lines[index])
        )
        if match is None:
            continue
        level = len(match.group(1))
        title = match.group(2).strip()
        headings[level - 1 :] = [title]
        if title.casefold() in INLINE_SECTION_TITLES:
            continue
        if index > section_start and _has_substantive_body(lines[section_start:index]):
            yield section_headings, section_start, index - 1
            section_start = index
        else:
            # Keep structural container headings in the text, but use the nearest one as metadata.
            section_start = min(section_start, index)
        section_headings = tuple(headings)

    if section_start < len(lines) and _has_substantive_body(lines[section_start:]):
        yield section_headings, section_start, len(lines) - 1


def _fence_state(lines: list[str]) -> _FenceLayout:
    """Return fence contexts and literal-include spans so sections and cuts agree."""
    count = len(lines)
    before: list[Fence | None] = [None] * count
    after: list[Fence | None] = [None] * count
    outside_blank = [False] * count
    inside_blank = [False] * count
    in_atomic = [False] * count
    span_end = list(range(count))
    open_fence: Fence | None = None
    index = 0
    while index < count:
        line = lines[index]
        if LITERAL_INCLUDE.match(line):
            last = _literal_include_end(lines, index) - 1
            for position in range(index, last + 1):
                before[position] = open_fence
                after[position] = open_fence
                in_atomic[position] = True
                span_end[position] = last
            index = last + 1
            continue
        before[index] = open_fence
        open_fence = _advance_layout_fence(open_fence, line)
        after[index] = open_fence
        if not line.strip():
            outside_blank[index] = open_fence is None
            inside_blank[index] = before[index] is not None
        index += 1
    return _FenceLayout(before, after, outside_blank, inside_blank, in_atomic, span_end)


def _rebalance_ranges(
    ranges: list[tuple[int, int]],
    lines: list[str],
    cost: Callable[[int, int], int],
    layout: _FenceLayout,
) -> list[tuple[int, int]]:
    """Avoid tiny trailing orphan chunks by merging or re-cutting the last two ranges."""
    while len(ranges) >= 2:
        prev_start, prev_end = ranges[-2]
        start, end = ranges[-1]
        if cost(start, end) >= MIN_TRAILING_CHARS:
            break
        if cost(prev_start, end) <= MAX_CHUNK_CHARS:
            ranges[-2:] = [(prev_start, end)]
            continue
        best: tuple[int, int, int] | None = None
        for cut in range(prev_start + 1, prev_end):
            if layout.in_atomic[cut] or not lines[cut].strip():
                continue
            right_start = cut + 1
            while (
                right_start <= end
                and not layout.in_atomic[right_start]
                and not lines[right_start].strip()
                and layout.before[right_start] is None
            ):
                right_start += 1
            if right_start > end or layout.in_atomic[right_start]:
                continue
            left = cost(prev_start, cut)
            right = cost(right_start, end)
            if left > MAX_CHUNK_CHARS or right > MAX_CHUNK_CHARS:
                continue
            score = max(left, right)
            if best is None or score < best[0]:
                best = (score, cut, right_start)
        if best is None:
            break
        ranges[-2:] = [(prev_start, best[1]), (best[2], end)]
    return ranges


def _lead_in_start(
    lines: list[str],
    layout: _FenceLayout,
    cost: Callable[[int, int], int],
    range_start: int,
    range_end: int,
    block_start: int,
) -> int | None:
    """Return the start of a short lead-in paragraph introducing a dependent block."""
    if layout.before[block_start] is not None or not DEPENDENT_BLOCK.match(lines[block_start]):
        return None
    block_line = lines[block_start]
    if (
        NUMBERED_BLOCK.match(block_line)
        and len(block_line.strip()) <= NUMBERED_HEADING_MAX_CHARS
        and (block_start + 1 >= len(lines) or not lines[block_start + 1].strip())
    ):
        return None
    lead_start = range_end
    while (
        lead_start > range_start
        and lines[lead_start - 1].strip()
        and not HEADING.match(lines[lead_start - 1])
    ):
        lead_start -= 1
    if HEADING.match(lines[lead_start]) or DEPENDENT_BLOCK.match(lines[lead_start]):
        return None
    if cost(lead_start, range_end) > LEAD_IN_MAX_CHARS:
        return None
    if not any(
        lines[position].strip() and not HEADING.match(lines[position])
        for position in range(range_start, lead_start)
    ):
        return None
    # A paragraph containing list, quote, table, or fence lines is part of the preceding
    # block, not a pure introduction to the block that follows it.
    if any(
        DEPENDENT_BLOCK.match(lines[position])
        or layout.before[position] is not None
        or layout.after[position] is not None
        or layout.in_atomic[position]
        for position in range(lead_start, range_end + 1)
    ):
        return None
    # An indented paragraph that continues the preceding list item (for example the last
    # paragraph of a `- **dim**` definition) belongs with that item, not with the next one.
    # Indented leads whose block is at the same depth, such as a quote inside a footnote,
    # still move: the scan stops at the first top-level non-list line above the lead.
    lead_indent = len(lines[lead_start]) - len(lines[lead_start].lstrip())
    block_indent = len(block_line) - len(block_line.lstrip())
    if lead_indent > 0 and block_indent < lead_indent:
        position = lead_start - 1
        while position >= range_start:
            if not lines[position].strip():
                position -= 1
                continue
            if layout.before[position] is not None:
                break
            indent = len(lines[position]) - len(lines[position].lstrip())
            if indent == 0 and not DEPENDENT_BLOCK.match(lines[position]):
                break
            if indent < lead_indent and DEPENDENT_BLOCK.match(lines[position]):
                return None
            position -= 1
    return lead_start


def _bounded_ranges(
    lines: list[str],
    start: int,
    end: int,
    layout: _FenceLayout,
    cost: Callable[[int, int], int],
) -> list[tuple[int, int]]:
    """Split a section into non-overlapping ranges that never cut atomic spans."""

    def trim_pair(a: int, b: int) -> tuple[int, int]:
        while a <= b and not layout.in_atomic[a] and not lines[a].strip():
            a += 1
        while b > a and not layout.in_atomic[b] and not lines[b].strip():
            b -= 1
        return a, b

    ranges: list[tuple[int, int]] = []
    chunk_start = start
    index = start
    cur_end: int | None = None
    last_outside_cut: int | None = None
    last_inside_cut: int | None = None

    def keep_lead_in(chunk_end: int) -> int:
        """Cut before a short paragraph that introduces the quote, list, or table coming next."""
        block_start, _ = trim_pair(chunk_end + 1, end)
        if block_start > end:
            return chunk_end
        lead_start = _lead_in_start(lines, layout, cost, chunk_start, chunk_end, block_start)
        if lead_start is None:
            return chunk_end
        block_end = block_start
        while block_end <= end and lines[block_end].strip():
            block_end += 1
        block_end = min(block_end - 1, end)
        if cost(lead_start, block_end) > MAX_CHUNK_CHARS:
            return chunk_end
        return trim_pair(chunk_start, lead_start - 1)[1]

    while index <= end:
        unit_start = index
        unit_end = min(layout.span_end[index], end)
        if cur_end is not None and cost(*trim_pair(chunk_start, unit_end)) > MAX_CHUNK_CHARS:
            cut_candidates: list[int] = []
            if last_outside_cut is not None and last_outside_cut >= chunk_start:
                pair = trim_pair(chunk_start, last_outside_cut)
                outside_cost = cost(*pair)
                if (
                    pair[0] <= pair[1]
                    and outside_cost >= MAX_CHUNK_CHARS * OUTSIDE_BREAK_MIN_RATIO
                    and outside_cost <= MAX_CHUNK_CHARS
                ):
                    cut_candidates.append(pair[1])
            for candidate in (last_inside_cut, last_outside_cut):
                if candidate is not None and candidate > chunk_start:
                    pair = trim_pair(chunk_start, candidate)
                    if pair[0] < pair[1] and cost(*pair) <= MAX_CHUNK_CHARS:
                        cut_candidates.append(pair[1])
            fallback = trim_pair(chunk_start, cur_end)
            chunk_end = cut_candidates[0] if cut_candidates else fallback[1]
            chunk_end = min(max(chunk_end, chunk_start), fallback[1])
            chunk_end = keep_lead_in(chunk_end)
            first_start, first_end = trim_pair(chunk_start, chunk_end)
            if first_start <= first_end:
                ranges.append((first_start, first_end))
                next_start = first_end + 1
            else:
                next_start = chunk_start + 1
            while (
                next_start < unit_start
                and not layout.in_atomic[next_start]
                and not lines[next_start].strip()
                and layout.before[next_start] is None
            ):
                next_start += 1
            chunk_start = next_start
            index = next_start
            cur_end = None
            last_outside_cut = last_inside_cut = None
            continue

        cur_end = unit_end
        if layout.outside_blank[unit_end] or layout.inside_blank[unit_end]:
            cut = unit_end - 1
            if cut >= chunk_start and lines[cut].strip() and not layout.in_atomic[cut]:
                if layout.outside_blank[unit_end]:
                    last_outside_cut = cut
                else:
                    last_inside_cut = cut
        index = unit_end + 1

    if cur_end is not None:
        last_start, last_end = trim_pair(chunk_start, cur_end)
        if last_start <= last_end:
            ranges.append((last_start, last_end))
    ranges = _rebalance_ranges(ranges, lines, cost, layout)
    for position in range(len(ranges) - 1):
        left_start, left_end = ranges[position]
        right_start, right_end = ranges[position + 1]
        lead_start = _lead_in_start(lines, layout, cost, left_start, left_end, right_start)
        if lead_start is None or cost(lead_start, right_end) > MAX_CHUNK_CHARS:
            continue
        ranges[position] = (left_start, trim_pair(left_start, lead_start - 1)[1])
        ranges[position + 1] = (lead_start, right_end)
    return ranges


def _matches(path: str, patterns: tuple[str, ...]) -> bool:
    candidate = Path(path)
    return any(
        candidate.is_relative_to(Path(pattern.removesuffix("/**")))
        if pattern.endswith("/**")
        else candidate == Path(pattern)
        for pattern in patterns
    )


def _include_target(page_path: str, relative_target: str, documents: dict[str, str]) -> str:
    target = normpath((Path(page_path).parent / relative_target).as_posix())
    if target.startswith("../") or target not in documents:
        raise DocumentBuildError(f"literal include not found: {page_path}: {relative_target}")
    return target


def _range_cost_fn(
    lines: list[str],
    layout: _FenceLayout,
    *,
    page_path: str,
    documents: dict[str, str],
) -> Callable[[int, int], int]:
    """Return a prefix-sum cost function bounding rendered chunk length including wrappers."""
    count = len(lines)
    chars = [0] * count
    pieces = [0] * count
    index = 0
    while index < count:
        if layout.in_atomic[index]:
            last = layout.span_end[index]
            match = LITERAL_INCLUDE.match(lines[index])
            if match is None:
                raise DocumentBuildError(f"literal include state mismatch: {page_path}:{index + 1}")
            target = _include_target(page_path, match.group(1), documents)
            suffix = Path(target).suffix.lstrip(".")
            body = documents[target].rstrip()
            chars[index] = (len(suffix) + 3) + len(body) + 3
            pieces[index] = 3
            for position in range(index + 1, last + 1):
                chars[position] = 0
                pieces[position] = 0
            index = last + 1
            continue
        chars[index] = len(lines[index])
        pieces[index] = 1
        index += 1

    prefix_chars = [0] * (count + 1)
    prefix_pieces = [0] * (count + 1)
    for i in range(count):
        prefix_chars[i + 1] = prefix_chars[i] + chars[i]
        prefix_pieces[i + 1] = prefix_pieces[i] + pieces[i]
    max_close_len = max(
        (len(m.group(1)) for line in lines if (m := FENCE_LINE.match(line.lstrip()))),
        default=3,
    )

    def cost(a: int, b: int) -> int:
        if a > b:
            return 0
        body_chars = prefix_chars[b + 1] - prefix_chars[a]
        joins = max(0, prefix_pieces[b + 1] - prefix_pieces[a] - 1)
        opening = layout.before[a]
        open_extra = (len(opening.line) + 1) if opening is not None else 0
        close_extra = max_close_len + 1
        return body_chars + joins + open_extra + close_extra

    return cost


def _commonmark_open_fence(text: str) -> Fence | None:
    """Return the CommonMark fence left open at the end of text, if any."""
    open_fence: Fence | None = None
    for line in text.splitlines():
        open_fence = _advance_fence(open_fence, line)
    return open_fence


def _render_range(
    lines: list[str],
    start: int,
    end: int,
    *,
    page_path: str,
    documents: dict[str, str],
) -> tuple[str, tuple[str, ...]]:
    rendered: list[str] = []
    included_paths: list[str] = []
    index = start
    while index <= end:
        line = lines[index]
        match = LITERAL_INCLUDE.match(line)
        if match is None:
            rendered.append(line)
            index += 1
            continue

        target = _include_target(page_path, match.group(1), documents)
        suffix = Path(target).suffix.lstrip(".")
        rendered.extend((f"```{suffix}", documents[target].rstrip(), "```"))
        included_paths.append(target)
        index = min(end + 1, _literal_include_end(lines, index))
    return "\n".join(rendered).strip(), tuple(included_paths)


def _chunks_for_file(
    content: str,
    *,
    source_id: str,
    revision: str,
    path: str,
    documents: dict[str, str],
) -> Iterator[DocumentChunk]:
    lines = content.splitlines()
    layout = _fence_state(lines)
    cost = _range_cost_fn(lines, layout, page_path=path, documents=documents)
    for headings, section_start, section_end in _sections(lines, layout):
        for start, end in _bounded_ranges(lines, section_start, section_end, layout, cost):
            while start <= end and not layout.in_atomic[start] and not lines[start].strip():
                start += 1
            while end > start and not layout.in_atomic[end] and not lines[end].strip():
                end -= 1
            if start > end:
                continue
            text, included_paths = _render_range(
                lines,
                start,
                end,
                page_path=path,
                documents=documents,
            )
            if not text:
                continue
            opening = layout.before[start]
            if opening is not None:
                text = f"{opening.line}\n{text}"
            still_open = _commonmark_open_fence(text)
            if still_open is not None:
                text = f"{text}\n{still_open.char * still_open.length}"
            content_hash = hashlib.sha256(text.encode()).hexdigest()
            identity = f"{source_id}\0{revision}\0{path}\0{start + 1}\0{end + 1}\0{content_hash}"
            yield DocumentChunk(
                id=hashlib.sha256(identity.encode()).hexdigest()[:32],
                source_id=source_id,
                revision=revision,
                path=path,
                headings=headings,
                included_paths=included_paths,
                line_start=start + 1,
                line_end=end + 1,
                text=text,
                sha256=content_hash,
            )


def _atomic_replace_temporary(temporary_path: Path, destination: Path) -> None:
    gc.collect()
    for _ in range(20):
        try:
            temporary_path.replace(destination)
            return
        except PermissionError:
            gc.collect()
            time.sleep(0.05)
    raise PermissionError(f"could not replace temporary file: {temporary_path}")


def build_documents(source_id: str, data_dir: Path | None = None) -> tuple[DocumentChunk, ...]:
    """Verify raw files and build deterministic chunks for one source."""
    data_dir = data_dir or data_directory()
    record_path = data_dir / "records" / f"{source_id}.json"
    if not record_path.is_file():
        raise DocumentBuildError(f"ingestion record not found: {source_id}")
    try:
        record = IngestionRecord.model_validate_json(record_path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise DocumentBuildError(f"invalid ingestion record: {source_id}") from error
    if record.source_id != source_id:
        raise DocumentBuildError("ingestion record source ID does not match its filename")
    registry = {source.id: source for source in load_registry().sources}
    source = registry.get(source_id)
    if source is None or source.revision != record.revision:
        raise DocumentBuildError(f"source registry does not match ingestion record: {source_id}")

    documents: dict[str, str] = {}
    raw_dir = data_dir / "raw" / source_id
    for file_record in record.files:
        path = raw_dir.joinpath(*Path(file_record.path).parts)
        if not path.is_file():
            raise DocumentBuildError(f"ingested file is missing: {file_record.path}")
        content_bytes = path.read_bytes()
        if hashlib.sha256(content_bytes).hexdigest() != file_record.sha256:
            raise DocumentBuildError(f"checksum mismatch: {file_record.path}")
        try:
            content = content_bytes.decode("utf-8")
        except UnicodeDecodeError as error:
            raise DocumentBuildError(f"document is not UTF-8: {file_record.path}") from error
        documents[file_record.path] = content

    chunks: list[DocumentChunk] = []
    for file_record in record.files:
        if not _matches(file_record.path, record.document_paths) or _matches(
            file_record.path, source.excluded_document_paths
        ):
            continue
        chunks.extend(
            _chunks_for_file(
                documents[file_record.path],
                source_id=source_id,
                revision=record.revision,
                path=file_record.path,
                documents=documents,
            )
        )

    output_dir = data_dir / "chunks"
    output_dir.mkdir(parents=True, exist_ok=True)
    output_path = output_dir / f"{source_id}.jsonl"
    with tempfile.NamedTemporaryFile(
        mode="w",
        encoding="utf-8",
        dir=output_dir,
        prefix=f".{source_id}-",
        suffix=".jsonl",
        delete=False,
    ) as stream:
        temporary_path = Path(stream.name)
        for chunk in chunks:
            stream.write(json.dumps(chunk.model_dump(mode="json"), ensure_ascii=False) + "\n")
    _atomic_replace_temporary(temporary_path, output_path)
    return tuple(chunks)


def _parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="Build citation-ready documentation chunks")
    parser.add_argument("source_id", help="ID of an ingested documentation source")
    parser.add_argument(
        "--data-dir",
        type=Path,
        default=data_directory(),
        help="storage directory (default: data)",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> None:
    """Run the document build command."""
    parser = _parser()
    args = parser.parse_args(argv)
    try:
        chunks = build_documents(args.source_id, args.data_dir)
    except (DocumentBuildError, IngestionError) as error:
        parser.error(str(error))
    print(f"Built {len(chunks)} chunks from {args.source_id}")


if __name__ == "__main__":
    main()
