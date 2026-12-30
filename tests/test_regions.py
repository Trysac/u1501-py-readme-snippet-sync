"""Extraction of marked regions from source files."""

from __future__ import annotations

from pathlib import Path

import pytest

from py_readme_snippet_sync import (
    DuplicateRegionError,
    RegionData,
    RegionNotFoundError,
    SourceFileNotFoundError,
    SourceReadError,
    UnclosedRegionError,
    extract_region,
)


def _source(tmp_path: Path, text: str) -> Path:
    path = tmp_path / "source.txt"
    path.write_bytes(text.encode("utf-8"))
    return path


def test_region_has_its_lines_and_the_lines_of_its_markers(tmp_path: Path) -> None:
    source = _source(tmp_path, "before\n# >>> region a\none\ntwo\n# <<< region a\nafter\n")

    assert extract_region(source, "a") == RegionData(("one", "two"), 2, 5)


@pytest.mark.parametrize(
    ("start", "end"),
    [
        ("# >>> region a", "# <<< region a"),
        ("#>>> region a", "#<<<region a"),
        ("// >>> region a", "// <<< region a"),
        ("-- >>> region a", "-- <<< region a"),
        (";; >>> region a", ";; <<< region a"),
        ("% >>> region a", "% <<< region a"),
        ("/* >>> region a */", "/* <<< region a */"),
        ("<!-- >>> region a -->", "<!-- <<< region a -->"),
        ("    // >>>  region  a  ", "\t// <<< region a"),
    ],
)
def test_markers_of_the_usual_comment_styles(tmp_path: Path, start: str, end: str) -> None:
    source = _source(tmp_path, f"{start}\nbody\n{end}\n")

    assert extract_region(source, "a").lines == ("body",)


@pytest.mark.parametrize(
    "line",
    [
        'text = "# >>> region a"',
        ">>> region a",
        "# >>> region ab",
        "# >>> region a and more",
        "# region a",
    ],
)
def test_other_lines_are_not_markers(tmp_path: Path, line: str) -> None:
    source = _source(tmp_path, f"{line}\nbody\n# <<< region a\n")

    with pytest.raises(RegionNotFoundError):
        extract_region(source, "a")


def test_shared_indentation_and_outer_blank_lines_are_dropped(tmp_path: Path) -> None:
    source = _source(
        tmp_path, "# >>> region a\n\n    if x:\n\n        y()\n   \n\n# <<< region a\n"
    )

    assert extract_region(source, "a").lines == ("if x:", "", "    y()")


def test_mixed_tabs_and_spaces_share_only_their_common_start(tmp_path: Path) -> None:
    source = _source(tmp_path, "# >>> region a\n\t  x\n\t\ty\n# <<< region a\n")

    assert extract_region(source, "a").lines == ("  x", "\ty")


def test_markers_of_other_regions_are_left_out(tmp_path: Path) -> None:
    text = (
        "# >>> region outer\none\n# >>> region inner\ntwo\n# <<< region inner\n# <<< region outer\n"
    )
    source = _source(tmp_path, text)

    assert extract_region(source, "outer").lines == ("one", "two")
    assert extract_region(source, "inner").lines == ("two",)


def test_empty_region_has_no_lines(tmp_path: Path) -> None:
    source = _source(tmp_path, "# >>> region a\n\n# <<< region a\n")

    assert extract_region(source, "a").lines == ()


def test_only_newlines_split_lines(tmp_path: Path) -> None:
    source = _source(
        tmp_path, "\ufeff# >>> region a\r\none\x0ctwo\u2028three\r\n# <<< region a\r\n"
    )

    assert extract_region(source, "a").lines == ("one\x0ctwo\u2028three",)


def test_region_not_closed_names_file_and_line_of_its_start(tmp_path: Path) -> None:
    source = _source(tmp_path, "# <<< region a\n\n# >>> region a\nbody\n# <<< region b\n")

    with pytest.raises(UnclosedRegionError) as caught:
        extract_region(source, "a")

    assert str(caught.value) == f"{source}:3: region 'a' is not closed"
    assert (caught.value.file, caught.value.line) == (source, 3)


def test_region_opened_twice_is_an_error(tmp_path: Path) -> None:
    pair = "# >>> region a\nbody\n# <<< region a\n"
    source = _source(tmp_path, pair + pair)

    with pytest.raises(DuplicateRegionError) as caught:
        extract_region(source, "a")

    assert str(caught.value) == f"{source}:4: region 'a' is already opened on line 1"


def test_missing_region_and_missing_file(tmp_path: Path) -> None:
    source = _source(tmp_path, "body\n")

    with pytest.raises(RegionNotFoundError, match="region 'a' not found"):
        extract_region(source, "a")
    with pytest.raises(SourceFileNotFoundError, match="source file not found"):
        extract_region(tmp_path / "none.py", "a")


def test_unreadable_sources(tmp_path: Path) -> None:
    binary = tmp_path / "binary.py"
    binary.write_bytes(b"\xff\xfe\x00")

    with pytest.raises(SourceReadError, match="not UTF-8 text"):
        extract_region(binary, "a")
    with pytest.raises(SourceReadError, match="cannot read the source file: "):
        extract_region(tmp_path, "a")
