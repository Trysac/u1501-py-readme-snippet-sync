"""Marked regions of source files."""

from __future__ import annotations

import re
from dataclasses import dataclass
from itertools import takewhile
from pathlib import Path

from .errors import (
    DuplicateRegionError,
    RegionNotFoundError,
    SourceFileNotFoundError,
    SourceReadError,
    UnclosedRegionError,
)

# One marker per line, alone inside a comment of the usual languages.
_MARKER = re.compile(
    r"^\s*(?:#+|//+|--|;+|%+|/\*+|<!--)\s*"
    r"(?P<kind>>>>|<<<)\s*region\s+(?P<name>\S+?)"
    r"\s*(?:\*/|-->)?\s*$"
)


@dataclass(frozen=True)
class RegionData:
    """The content of a marked region and the lines of its two markers (from 1)."""

    lines: tuple[str, ...]
    start_line: int
    end_line: int


def extract_region(source_path: Path, region_name: str) -> RegionData:
    """Extract the content of a marked region from *source_path*.

    The region goes from the comment ``>>> region <name>`` to the comment
    ``<<< region <name>``. The markers, the markers of other regions inside it, the blank
    lines at both ends and the indentation that all its lines share are left out.

    Raises:
        SourceFileNotFoundError: If the source file does not exist.
        SourceReadError: If the source file cannot be read as UTF-8 text.
        RegionNotFoundError: If the file has no region with that name.
        DuplicateRegionError: If the file opens the region more than once.
        UnclosedRegionError: If the region has no end marker after its start marker.
    """
    lines = _read_lines(source_path)
    markers = [_MARKER.match(line) for line in lines]
    found = [
        (index, match["kind"])
        for index, match in enumerate(markers)
        if match and match["name"] == region_name
    ]
    starts = [index for index, kind in found if kind == ">>>"]
    if not starts:
        raise RegionNotFoundError(f"region {region_name!r} not found", file=source_path)
    start = starts[0]
    if len(starts) > 1:
        raise DuplicateRegionError(
            f"region {region_name!r} is already opened on line {start + 1}",
            file=source_path,
            line=starts[1] + 1,
        )
    end = next((index for index, kind in found if kind == "<<<" and index > start), None)
    if end is None:
        raise UnclosedRegionError(
            f"region {region_name!r} is not closed", file=source_path, line=start + 1
        )
    content = [lines[index] for index in range(start + 1, end) if markers[index] is None]
    return RegionData(tuple(_tidy(content)), start + 1, end + 1)


def _read_lines(path: Path) -> list[str]:
    try:
        text = path.read_bytes().decode("utf-8-sig")
    except FileNotFoundError as exc:
        raise SourceFileNotFoundError("source file not found", file=path) from exc
    except OSError as exc:
        reason = exc.strerror or type(exc).__name__
        raise SourceReadError(f"cannot read the source file: {reason}", file=path) from exc
    except UnicodeDecodeError as exc:
        raise SourceReadError("the source file is not UTF-8 text", file=path) from exc
    return [line.removesuffix("\r") for line in text.split("\n")]


def _tidy(lines: list[str]) -> list[str]:
    """Drop the blank lines at both ends and the indentation shared by the other lines."""
    filled = [index for index, line in enumerate(lines) if line.strip()]
    if not filled:
        return []
    kept = lines[filled[0] : filled[-1] + 1]
    indents = [line[: len(line) - len(line.lstrip(" \t"))] for line in kept if line.strip()]
    # What the first and the last of the sorted indents share is shared by all of them.
    ends = zip(min(indents), max(indents), strict=False)
    shared = sum(1 for _ in takewhile(lambda pair: pair[0] == pair[1], ends))
    return [line[shared:] if line.strip() else "" for line in kept]
