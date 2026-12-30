"""Rewriting the snippet blocks of a README."""

from __future__ import annotations

from itertools import product
from pathlib import Path

import pytest

from py_readme_snippet_sync import (
    PyReadmeSnippetSyncError,
    ReadmeParseError,
    ReadmeReadError,
    SyncReport,
    check_readme,
    sync_readme,
)

SOURCE = "# >>> region r\ndef f() -> int:\n    return 1\n# <<< region r\n"
BLOCK = "```python snippet path=a.py region=r\n{}```\n"


def _project(tmp_path: Path, readme: str, source: str = SOURCE) -> Path:
    (tmp_path / "a.py").write_bytes(source.encode("utf-8"))
    path = tmp_path / "README.md"
    path.write_bytes(readme.encode("utf-8"))
    return path


def test_block_is_filled_from_marked_region(tmp_path: Path) -> None:
    readme = _project(tmp_path, "# Title\n\n" + BLOCK.format("old\n") + "\nend\n")

    assert sync_readme(readme) == SyncReport(blocks_found=1, blocks_changed=1)

    expected = "# Title\n\n" + BLOCK.format("def f() -> int:\n    return 1\n") + "\nend\n"
    assert readme.read_bytes() == expected.encode("utf-8")


def test_sync_twice_changes_nothing(tmp_path: Path) -> None:
    readme = _project(tmp_path, BLOCK.format("") + "text\n" + BLOCK.format("a\nb\nc\nd\n"))
    assert sync_readme(readme) == SyncReport(2, 2)
    first = readme.read_bytes()
    readme.chmod(0o444)  # a second write would fail

    assert sync_readme(readme) == SyncReport(2, 0)

    assert readme.read_bytes() == first
    readme.chmod(0o644)


def test_several_blocks_of_any_length_keep_the_text_around_them(tmp_path: Path) -> None:
    source = "".join(
        f"# >>> region r{size}\n" + "new\n" * size + f"# <<< region r{size}\n" for size in range(4)
    )

    def document(sizes: tuple[int, ...], word: str) -> str:
        blocks = [
            f"text {place}\n```snippet path=a.py region=r{size}\n" + word + "```\n"
            for place, size in enumerate(sizes)
        ]
        return "".join(blocks) + "end"

    for sizes in product(range(4), repeat=3):
        readme = _project(tmp_path, document(sizes, "old\nold\n"), source)
        sync_readme(readme)

        parts = [
            f"text {place}\n```snippet path=a.py region=r{size}\n" + "new\n" * size + "```\n"
            for place, size in enumerate(sizes)
        ]
        assert readme.read_text(encoding="utf-8") == "".join(parts) + "end"
        assert check_readme(readme).mismatches == ()


def test_line_endings_and_byte_order_mark_are_kept(tmp_path: Path) -> None:
    text = "\ufeff" + BLOCK.format("old\n").replace("\n", "\r\n") + "unix\nlast"
    readme = _project(tmp_path, text)

    sync_readme(readme)

    filled = BLOCK.format("def f() -> int:\n    return 1\n").replace("\n", "\r\n")
    assert readme.read_bytes() == ("\ufeff" + filled + "unix\nlast").encode("utf-8")


def test_a_region_that_would_close_the_block_needs_a_longer_fence(tmp_path: Path) -> None:
    source = "# >>> region r\n```\ncode\n```\n# <<< region r\n"
    readme = _project(tmp_path, BLOCK.format(""), source)

    with pytest.raises(ReadmeParseError, match="use a longer fence"):
        sync_readme(readme)

    readme = _project(tmp_path, "````snippet path=a.py region=r\n````\n", source)
    sync_readme(readme)
    assert readme.read_text(encoding="utf-8") == (
        "````snippet path=a.py region=r\n```\ncode\n```\n````\n"
    )


def test_an_error_leaves_the_readme_as_it_was(tmp_path: Path) -> None:
    text = BLOCK.format("old\n") + "```snippet path=a.py region=none\n```\n"
    readme = _project(tmp_path, text)

    with pytest.raises(PyReadmeSnippetSyncError):
        sync_readme(readme)

    assert readme.read_bytes() == text.encode("utf-8")


def test_readme_that_cannot_be_read(tmp_path: Path) -> None:
    binary = tmp_path / "binary.md"
    binary.write_bytes(b"\xff\xfe")

    with pytest.raises(ReadmeReadError, match="the README is not UTF-8 text"):
        sync_readme(binary)
    with pytest.raises(ReadmeReadError, match=r"none\.md: cannot read the README: "):
        sync_readme(tmp_path / "none.md")


def test_readme_that_cannot_be_written(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    readme = _project(tmp_path, BLOCK.format("old\n"))

    def refuse(_path: Path, _data: bytes) -> int:
        raise PermissionError(13, "Permission denied")

    monkeypatch.setattr(Path, "write_bytes", refuse)

    with pytest.raises(ReadmeReadError, match="cannot write the README: Permission denied"):
        sync_readme(readme)
