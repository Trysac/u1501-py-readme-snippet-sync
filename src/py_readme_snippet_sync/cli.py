"""Command-line interface for py-readme-snippet-sync."""

from __future__ import annotations

import argparse
import difflib
import sys
from collections.abc import Sequence
from pathlib import Path

from . import __version__
from .core import Drift, check_readme, sync_readme
from .errors import PyReadmeSnippetSyncError

EXIT_OK = 0
EXIT_DRIFT = 1
EXIT_ERROR = 2


def build_parser() -> argparse.ArgumentParser:
    """Build the argument parser for the CLI."""
    parser = argparse.ArgumentParser(
        prog="py-readme-snippet-sync",
        description="Keep the code blocks of a README in sync with marked source regions.",
        epilog="Exit codes: 0 done or in sync, 1 check found a drift, 2 usage or file error.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    for name, text in (
        ("sync", "Rewrite the snippet blocks of the README."),
        ("check", "Compare the snippet blocks with their regions; write nothing."),
    ):
        command = commands.add_parser(name, help=text, description=text)
        command.add_argument("readme", type=Path, help="Path of the Markdown README.")
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    """Run the CLI and return its exit code; every message goes to standard error.

    Args:
        argv: Command-line arguments. Defaults to ``sys.argv[1:]``.

    Returns:
        0 when done or in sync, 1 when ``check`` finds a drift, 2 on an error.
    """
    args = build_parser().parse_args(argv)
    readme: Path = args.readme
    try:
        if args.command == "sync":
            synced = sync_readme(readme)
            _say(f"{readme}: {synced.blocks_changed} of {synced.blocks_found} blocks updated")
            return EXIT_OK
        checked = check_readme(readme)
    except PyReadmeSnippetSyncError as exc:
        _say(f"error: {exc}")
        return EXIT_ERROR
    for drift in checked.mismatches:
        _say(_describe(readme, drift))
    _say(f"{readme}: {len(checked.mismatches)} of {checked.blocks_found} blocks out of sync")
    return EXIT_DRIFT if checked.mismatches else EXIT_OK


def _describe(readme: Path, drift: Drift) -> str:
    block = drift.block
    source = f"{block.source_path} region {block.region_name}"
    diff = difflib.unified_diff(
        drift.actual, drift.expected, fromfile=str(readme), tofile=source, lineterm=""
    )
    return "\n".join([f"{readme}:{block.start_line}: differs from {source}", *diff])


def _say(message: str) -> None:
    print(message, file=sys.stderr)
