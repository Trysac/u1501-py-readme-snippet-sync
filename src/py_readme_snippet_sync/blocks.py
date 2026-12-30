"""Snippet blocks of a Markdown README."""

from __future__ import annotations

import re
from collections.abc import Sequence
from dataclasses import dataclass
from pathlib import Path, PureWindowsPath

from .errors import ReadmeParseError

# ``lead`` is what may stand before a fence: indentation, block quotes and list markers.
_OPENING = re.compile(
    r"^(?P<lead>(?:[ \t>]|[-*+][ \t]|\d{1,9}[.)][ \t])*)"
    r"(?P<fence>`{3,}|~{3,})(?P<info>.*)$"
)
_CLOSING = re.compile(r"^(?P<lead>[ \t>]*)(?P<fence>`{3,}|~{3,})[ \t]*$")
_ATTRIBUTE = re.compile(
    r"""(?P<key>[^\s="']+)=(?:"(?P<quoted>[^"]*)"|(?P<bare>[^\s"']+))(?=\s|$)"""
)
_MAX_INDENT = 3


@dataclass(frozen=True)
class SnippetBlock:
    """A fenced code block that names a region of a source file.

    ``start_line`` and ``end_line`` are the lines of the two fences, counted from 1.
    ``indent`` is the indentation of the opening fence, which the content shares.
    """

    source_path: str
    region_name: str
    start_line: int
    end_line: int
    content_lines: tuple[str, ...]
    fence: str = "```"
    indent: str = ""

    def render(self, lines: Sequence[str]) -> tuple[str, ...]:
        """Return *lines* as they stand inside this block."""
        return tuple(self.indent + line if line else "" for line in lines)

    def closed_by(self, line: str) -> bool:
        """Say whether *line* inside this block would end it."""
        return _closes(line, self.indent, self.fence)


def read_snippet_blocks(lines: Sequence[str], readme_path: Path) -> list[SnippetBlock]:
    """Find every snippet block of a README, in order.

    A snippet block is a fenced code block whose info string is ``snippet`` and its
    attributes, with or without a language before: ``python snippet path=a.py region=b``.
    Fences inside other fenced blocks are text.

    Args:
        lines: The lines of the README, without newline characters.
        readme_path: Path of the README, used only for error messages.

    Raises:
        ReadmeParseError: If a snippet block is malformed, misplaced or not closed.
    """
    blocks: list[SnippetBlock] = []
    index = 0
    while index < len(lines):
        opening = _OPENING.match(lines[index])
        # The info string of a backtick fence cannot contain a backtick: that is inline code.
        if opening is None or (opening["fence"][0] == "`" and "`" in opening["info"]):
            index += 1
            continue
        lead, fence = opening["lead"], opening["fence"]
        attributes = _snippet_attributes(opening["info"])
        end = _find_end(lines, index + 1, lead, fence)
        if attributes is None:
            if end is not None:
                index = end + 1
            elif _is_plain(lead):
                break  # as in CommonMark, the block goes on to the end of the document
            else:
                index += 1
            continue
        line = index + 1
        if not _is_plain(lead):
            raise ReadmeParseError(
                "a snippet block must start its line, indented by at most 3 spaces",
                file=readme_path,
                line=line,
            )
        if end is None:
            raise ReadmeParseError("the snippet block is not closed", file=readme_path, line=line)
        path, region = _parse_attributes(attributes, readme_path, line)
        content = tuple(lines[index + 1 : end])
        blocks.append(SnippetBlock(path, region, line, end + 1, content, fence, lead))
        index = end + 1
    return blocks


def _is_plain(lead: str) -> bool:
    return len(lead) <= _MAX_INDENT and not lead.strip(" ")


def _closes(line: str, lead: str, fence: str) -> bool:
    closing = _CLOSING.match(line)
    if closing is None or not closing["fence"].startswith(fence):
        return False
    return len(closing["lead"].expandtabs(4)) <= len(lead.expandtabs(4)) + _MAX_INDENT


def _find_end(lines: Sequence[str], first: int, lead: str, fence: str) -> int | None:
    quoted = ">" in lead
    for index in range(first, len(lines)):
        if quoted and not lines[index].lstrip().startswith(">"):
            return index - 1  # the block quote ends, and the code block with it
        if _closes(lines[index], lead, fence):
            return index
    return None


def _snippet_attributes(info: str) -> str | None:
    """Return what follows the word ``snippet``, or None if this is another block."""
    match = re.match(r"\s*(?:[^\s=]+\s+)?snippet(?:\s+(?P<rest>.*))?$", info)
    return None if match is None else (match["rest"] or "").strip()


def _parse_attributes(text: str, readme_path: Path, line: int) -> tuple[str, str]:
    def error(message: str) -> ReadmeParseError:
        return ReadmeParseError(message, file=readme_path, line=line)

    values: dict[str, str] = {}
    position = 0
    while position < len(text):
        match = _ATTRIBUTE.match(text, position)
        if match is None:
            raise error(f"expected path=<file> and region=<name>, found {text[position:]!r}")
        key = match["key"]
        if key not in ("path", "region"):
            raise error(f"unknown snippet attribute {key!r}")
        if key in values:
            raise error(f"the attribute {key!r} is repeated")
        values[key] = match["bare"] if match["quoted"] is None else match["quoted"]
        position = match.end()
        position += len(text[position:]) - len(text[position:].lstrip())
    for key in ("path", "region"):
        if not values.get(key):
            raise error(f"missing {key!r} attribute in snippet block")
    if "\\" in values["path"] or PureWindowsPath(values["path"]).anchor:
        raise error("the path must be relative to the README, with forward slashes")
    return values["path"], values["region"]
