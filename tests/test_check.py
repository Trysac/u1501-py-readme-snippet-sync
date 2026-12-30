"""Comparing the snippet blocks of a README without writing it."""

from __future__ import annotations

from pathlib import Path

import pytest

from py_readme_snippet_sync import (
    CheckReport,
    PyReadmeSnippetSyncError,
    RegionNotFoundError,
    SourceFileNotFoundError,
    UnclosedRegionError,
    check_readme,
)

BLOCK = "```snippet path=a.py region=r\n{}```\n"


def _project(tmp_path: Path, readme: str, source: str) -> Path:
    (tmp_path / "a.py").write_text(source, encoding="utf-8")
    path = tmp_path / "README.md"
    path.write_text(readme, encoding="utf-8")
    return path


def test_drift_has_the_block_and_both_contents(tmp_path: Path) -> None:
    text = "title\n" + BLOCK.format("new\n") + BLOCK.format("old\n")
    readme = _project(tmp_path, text, "# >>> region r\nnew\n# <<< region r\n")

    report = check_readme(readme)

    assert report.blocks_found == 2
    (drift,) = report.mismatches
    assert (drift.block.start_line, drift.expected, drift.actual) == (5, ("new",), ("old",))
    assert readme.read_text(encoding="utf-8") == text


def test_readme_without_snippet_blocks_is_in_sync(tmp_path: Path) -> None:
    assert check_readme(_project(tmp_path, "text\n", "")) == CheckReport(0, ())


def test_line_endings_are_not_a_drift(tmp_path: Path) -> None:
    readme = _project(tmp_path, "", "# >>> region r\nnew\n# <<< region r\n")
    readme.write_bytes(BLOCK.format("new\n").replace("\n", "\r\n").encode("utf-8"))

    assert check_readme(readme).mismatches == ()


@pytest.mark.parametrize(
    ("block", "source", "error", "message"),
    [
        (
            "```snippet path=none.py region=r",
            "",
            SourceFileNotFoundError,
            "README.md:2: source file not found (none.py)",
        ),
        (
            "```snippet path=a.py region=r",
            "",
            RegionNotFoundError,
            "README.md:2: region 'r' not found (a.py)",
        ),
        (
            "```snippet path=a.py region=r",
            "x\n# >>> region r\n",
            UnclosedRegionError,
            "a.py:2: region 'r' is not closed",
        ),
    ],
)
def test_errors_name_file_and_line(
    tmp_path: Path, block: str, source: str, error: type[PyReadmeSnippetSyncError], message: str
) -> None:
    readme = _project(tmp_path, f"title\n{block}\n```\n", source)

    with pytest.raises(error) as caught:
        check_readme(readme)

    assert str(caught.value) == f"{tmp_path / message.split(':')[0]}:{message.split(':', 1)[1]}"
    assert caught.value.line == 2
