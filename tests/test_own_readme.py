"""The README of this repository is checked with the tool, and its sample output is real."""

from __future__ import annotations

import re
import shutil
from pathlib import Path

import pytest

from py_readme_snippet_sync import check_readme
from py_readme_snippet_sync.cli import main

ROOT = Path(__file__).parents[1]


def test_own_readme_is_in_sync() -> None:
    report = check_readme(ROOT / "README.md")

    assert report.blocks_found == 1
    assert report.mismatches == ()


def test_sample_output_of_the_readme_is_real(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]
) -> None:
    text = (ROOT / "README.md").read_text(encoding="utf-8")
    sample = re.search(r"```console\n\$ py-readme-snippet-sync (.+)\n((?:.*\n)+?)```\n", text)
    assert sample is not None
    shutil.copytree(ROOT / "examples", tmp_path / "examples")
    drifted = text.replace('    return f"Hello, {name}!"\n', '    return "Hello, " + name\n', 1)
    (tmp_path / "README.md").write_text(drifted, encoding="utf-8")
    monkeypatch.chdir(tmp_path)

    assert main(sample[1].split(" ")) == 1

    assert capsys.readouterr().err == sample[2]
