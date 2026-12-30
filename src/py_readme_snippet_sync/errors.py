"""Typed errors for py-readme-snippet-sync."""

from __future__ import annotations

from pathlib import Path


class PyReadmeSnippetSyncError(Exception):
    """Base class for all errors raised by py-readme-snippet-sync.

    ``code`` is a stable, machine-readable identifier. ``file`` and ``line`` say where the
    problem is; the text of the exception starts with them.
    """

    code = "PY_README_SNIPPET_SYNC_ERROR"

    def __init__(self, message: str, *, file: Path, line: int | None = None) -> None:
        self.message = message
        self.file = file
        self.line = line
        where = str(file) if line is None else f"{file}:{line}"
        super().__init__(f"{where}: {message}")


class ReadmeReadError(PyReadmeSnippetSyncError):
    """Raised when the README is missing, unreadable, not UTF-8 or cannot be written."""

    code = "README_READ_ERROR"


class ReadmeParseError(PyReadmeSnippetSyncError):
    """Raised when the README contains an invalid snippet block."""

    code = "README_PARSE_ERROR"


class SourceFileNotFoundError(PyReadmeSnippetSyncError):
    """Raised when a source file referenced by a snippet block is missing."""

    code = "SOURCE_FILE_NOT_FOUND"


class SourceReadError(PyReadmeSnippetSyncError):
    """Raised when a source file exists but cannot be read as UTF-8 text."""

    code = "SOURCE_READ_ERROR"


class RegionNotFoundError(PyReadmeSnippetSyncError):
    """Raised when a named region cannot be found in a source file."""

    code = "REGION_NOT_FOUND"


class DuplicateRegionError(PyReadmeSnippetSyncError):
    """Raised when a source file opens the same region more than once."""

    code = "DUPLICATE_REGION"


class UnclosedRegionError(PyReadmeSnippetSyncError):
    """Raised when a region has a start marker but no matching end marker."""

    code = "UNCLOSED_REGION"
