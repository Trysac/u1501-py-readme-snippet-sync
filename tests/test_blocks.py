"""Snippet blocks of a Markdown document."""

from __future__ import annotations

from pathlib import Path

import pytest

from py_readme_snippet_sync import ReadmeParseError, SnippetBlock, read_snippet_blocks

README = Path("README.md")
OPEN = "```python snippet path=a.py region=r"


def _blocks(text: str) -> list[SnippetBlock]:
    return read_snippet_blocks(text.split("\n"), README)


def test_block_has_its_attributes_lines_and_content() -> None:
    assert _blocks(f"title\n{OPEN}\none\n\ntwo\n```\nend") == [
        SnippetBlock("a.py", "r", 2, 6, ("one", "", "two"))
    ]


@pytest.mark.parametrize(
    ("info", "path", "region"),
    [
        ("snippet path=a.py region=r", "a.py", "r"),
        ("snippet region=r path=a.py", "a.py", "r"),
        ("c++ snippet   path=src/a.cpp   region=r  ", "src/a.cpp", "r"),
        ('python snippet path="my docs/a.py" region="r"', "my docs/a.py", "r"),
        ("python snippet path=../a.py region=r=1", "../a.py", "r=1"),
    ],
)
def test_info_strings(info: str, path: str, region: str) -> None:
    (block,) = _blocks(f"``` {info}\n```")

    assert (block.source_path, block.region_name) == (path, region)


@pytest.mark.parametrize("info", ["", "python", "snippets path=a.py", "python title=x snippet"])
def test_other_code_blocks_are_ignored(info: str) -> None:
    assert _blocks(f"```{info}\ntext\n```") == []


def test_inline_code_does_not_open_a_block() -> None:
    assert _blocks("```snippet path=a region=b``` is inline code\ntext") == []


@pytest.mark.parametrize(
    ("outer", "end"), [("````markdown", "````"), ("~~~", "~~~"), ("- ````", "  ````")]
)
def test_fences_inside_another_block_are_text(outer: str, end: str) -> None:
    text = f"{outer}\n{OPEN}\n```\n{end}\n{OPEN}\n```"

    assert [block.start_line for block in _blocks(text)] == [5]


def test_a_block_that_never_closes_hides_the_rest() -> None:
    assert _blocks(f"~~~\n{OPEN}\n```") == []


def test_a_code_block_ends_with_its_block_quote() -> None:
    text = f"> ```python\n> text\n\n{OPEN}\n```"

    assert [block.start_line for block in _blocks(text)] == [4]


@pytest.mark.parametrize("line", ["``", "~~~", "    ```", "```python", "x```"])
def test_lines_that_do_not_close_a_block(line: str) -> None:
    (block,) = _blocks(f"{OPEN}\n{line}\n```")

    assert block.content_lines == (line,)
    assert not block.closed_by(line)


@pytest.mark.parametrize("line", ["```", "`````", "   ```  "])
def test_lines_that_close_a_block(line: str) -> None:
    (block,) = _blocks(f"{OPEN}\n{line}")

    assert block.content_lines == ()
    assert block.closed_by(line)


def test_content_takes_the_indentation_of_the_fence() -> None:
    (block,) = _blocks(f"  {OPEN}\n  ```")

    assert block.render(["one", "", "  two"]) == ("  one", "", "    two")


@pytest.mark.parametrize(
    ("line", "message"),
    [
        ("```snippet", "missing 'path' attribute in snippet block"),
        ("```snippet path=a.py", "missing 'region' attribute in snippet block"),
        ('```snippet path="" region=r', "missing 'path' attribute in snippet block"),
        ("```snippet path=a path=b region=r", "the attribute 'path' is repeated"),
        ("```snippet path=a region=r lines=3", "unknown snippet attribute 'lines'"),
        ("```snippet a.py r", "expected path=<file> and region=<name>, found 'a.py r'"),
        ("```snippet path=/a region=r", "the path must be relative to the README"),
        ("```snippet path=C:/a region=r", "the path must be relative to the README"),
        ("```snippet path=src\\a region=r", "the path must be relative to the README"),
        (f"- {OPEN}", "a snippet block must start its line"),
        (f"> {OPEN}", "a snippet block must start its line"),
        (f"    {OPEN}", "a snippet block must start its line"),
    ],
)
def test_malformed_blocks_name_the_line(line: str, message: str) -> None:
    with pytest.raises(ReadmeParseError) as caught:
        _blocks(f"title\n\n{line}\n```")

    assert str(caught.value).startswith(f"README.md:3: {message}")
    assert caught.value.code == "README_PARSE_ERROR"


def test_a_snippet_block_that_is_not_closed_is_an_error() -> None:
    with pytest.raises(ReadmeParseError, match=r"^README\.md:2: the snippet block is not closed$"):
        _blocks(f"title\n{OPEN}\ntext")
