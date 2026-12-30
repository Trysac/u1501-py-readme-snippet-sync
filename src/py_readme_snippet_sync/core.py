"""Synchronise and check the snippet blocks of a README."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .blocks import SnippetBlock, read_snippet_blocks
from .errors import PyReadmeSnippetSyncError, ReadmeParseError, ReadmeReadError
from .regions import extract_region


@dataclass(frozen=True)
class Drift:
    """A snippet block whose content is not the one of its source region."""

    block: SnippetBlock
    expected: tuple[str, ...]
    actual: tuple[str, ...]


@dataclass(frozen=True)
class SyncReport:
    """Result of :func:`sync_readme`: blocks found and blocks whose content changed."""

    blocks_found: int
    blocks_changed: int


@dataclass(frozen=True)
class CheckReport:
    """Result of :func:`check_readme`; no mismatches means that the README is in sync."""

    blocks_found: int
    mismatches: tuple[Drift, ...]


def check_readme(readme_path: Path) -> CheckReport:
    """Compare every snippet block of *readme_path* with its source region.

    Nothing is written. Line endings are not compared.

    Raises:
        PyReadmeSnippetSyncError: A subclass that names the problem, with its file and line.
    """
    return _compare(_read_text(readme_path), readme_path)


def sync_readme(readme_path: Path) -> SyncReport:
    """Replace the content of every snippet block of *readme_path* with its source region.

    Every region is read before the README is written, so an error leaves it as it was.
    A README that is already in sync is not written. The rest of the text, its line endings
    included, is kept.

    Raises:
        PyReadmeSnippetSyncError: A subclass that names the problem, with its file and line.
    """
    text = _read_text(readme_path)
    report = _compare(text, readme_path)
    if report.mismatches:
        lines = text.split("\n")
        # From the last block to the first: the positions of the earlier ones stay valid.
        for drift in reversed(report.mismatches):
            block = drift.block
            ending = "\r" if lines[block.start_line - 1].endswith("\r") else ""
            lines[block.start_line : block.end_line - 1] = [x + ending for x in drift.expected]
        try:
            readme_path.write_bytes("\n".join(lines).encode("utf-8"))
        except OSError as exc:
            raise ReadmeReadError(
                f"cannot write the README: {_reason(exc)}", file=readme_path
            ) from exc
    return SyncReport(report.blocks_found, len(report.mismatches))


def _compare(text: str, readme_path: Path) -> CheckReport:
    lines = [line.removesuffix("\r") for line in text.removeprefix("\ufeff").split("\n")]
    blocks = read_snippet_blocks(lines, readme_path)
    drifts = []
    for block in blocks:
        expected = _expected(block, readme_path)
        if block.content_lines != expected:
            drifts.append(Drift(block, expected, block.content_lines))
    return CheckReport(len(blocks), tuple(drifts))


def _expected(block: SnippetBlock, readme_path: Path) -> tuple[str, ...]:
    try:
        region = extract_region(readme_path.parent / block.source_path, block.region_name)
    except PyReadmeSnippetSyncError as exc:
        if exc.line is not None:
            raise
        # Without a line in the source file, the block that names it is the place to look at.
        raise type(exc)(
            f"{exc.message} ({block.source_path})", file=readme_path, line=block.start_line
        ) from exc
    expected = block.render(region.lines)
    if any(block.closed_by(line) for line in expected):
        raise ReadmeParseError(
            f"region {block.region_name!r} has a line that closes this block; use a longer fence",
            file=readme_path,
            line=block.start_line,
        )
    return expected


def _read_text(readme_path: Path) -> str:
    try:
        return readme_path.read_bytes().decode("utf-8")
    except OSError as exc:
        raise ReadmeReadError(f"cannot read the README: {_reason(exc)}", file=readme_path) from exc
    except UnicodeDecodeError as exc:
        raise ReadmeReadError("the README is not UTF-8 text", file=readme_path) from exc


def _reason(exc: OSError) -> str:
    return exc.strerror or type(exc).__name__
