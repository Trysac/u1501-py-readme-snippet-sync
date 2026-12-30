"""Keep the code blocks of a README in sync with marked regions of source files.

A fenced code block of the README names a file and a region; two comments in that file,
``>>> region <name>`` and ``<<< region <name>``, mark the region. :func:`sync_readme`
rewrites the blocks and :func:`check_readme` only compares them.
"""

from __future__ import annotations

from .blocks import SnippetBlock, read_snippet_blocks
from .core import CheckReport, Drift, SyncReport, check_readme, sync_readme
from .errors import (
    DuplicateRegionError,
    PyReadmeSnippetSyncError,
    ReadmeParseError,
    ReadmeReadError,
    RegionNotFoundError,
    SourceFileNotFoundError,
    SourceReadError,
    UnclosedRegionError,
)
from .regions import RegionData, extract_region

__version__ = "0.1.0"

__all__ = [
    "CheckReport",
    "Drift",
    "DuplicateRegionError",
    "PyReadmeSnippetSyncError",
    "ReadmeParseError",
    "ReadmeReadError",
    "RegionData",
    "RegionNotFoundError",
    "SnippetBlock",
    "SourceFileNotFoundError",
    "SourceReadError",
    "SyncReport",
    "UnclosedRegionError",
    "__version__",
    "check_readme",
    "extract_region",
    "read_snippet_blocks",
    "sync_readme",
]
