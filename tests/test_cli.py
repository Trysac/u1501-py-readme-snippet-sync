"""The command, its output and its exit codes."""

from __future__ import annotations

import subprocess
import sys
from importlib.metadata import entry_points
from pathlib import Path

import pytest

from py_readme_snippet_sync import __version__
from py_readme_snippet_sync.cli import main


@pytest.fixture
def readme(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    (tmp_path / "a.py").write_text("# >>> region r\nnew\n# <<< region r\n", encoding="utf-8")
    path = tmp_path / "README.md"
    path.write_text("title\n```snippet path=a.py region=r\nold\n```\n", encoding="utf-8")
    monkeypatch.chdir(tmp_path)
    return path


def test_check_exits_1_on_drift(readme: Path, capsys: pytest.CaptureFixture[str]) -> None:
    before = readme.read_bytes()

    assert main(["check", "README.md"]) == 1

    out, err = capsys.readouterr()
    assert out == ""
    assert err.splitlines() == [
        "README.md:2: differs from a.py region r",
        "--- README.md",
        "+++ a.py region r",
        "@@ -1 +1 @@",
        "-old",
        "+new",
        "README.md: 1 of 1 blocks out of sync",
    ]
    assert readme.read_bytes() == before


def test_sync_then_check_exit_0(readme: Path, capsys: pytest.CaptureFixture[str]) -> None:
    assert main(["sync", "README.md"]) == 0
    assert main(["sync", "README.md"]) == 0
    assert main(["check", "README.md"]) == 0

    assert capsys.readouterr().err.splitlines() == [
        "README.md: 1 of 1 blocks updated",
        "README.md: 0 of 1 blocks updated",
        "README.md: 0 of 1 blocks out of sync",
    ]


@pytest.mark.parametrize("command", ["sync", "check"])
def test_errors_exit_2_with_file_and_line(
    readme: Path, capsys: pytest.CaptureFixture[str], command: str
) -> None:
    (readme.parent / "a.py").write_text("\n# >>> region r\n", encoding="utf-8")

    assert main([command, "README.md"]) == 2

    assert capsys.readouterr().err == "error: a.py:2: region 'r' is not closed\n"


@pytest.mark.parametrize("arguments", [[], ["sync"], ["other", "README.md"]])
def test_wrong_usage_exits_2(arguments: list[str]) -> None:
    with pytest.raises(SystemExit) as caught:
        main(arguments)

    assert caught.value.code == 2


def test_version(capsys: pytest.CaptureFixture[str]) -> None:
    with pytest.raises(SystemExit) as caught:
        main(["--version"])

    assert caught.value.code == 0
    assert capsys.readouterr().out == f"py-readme-snippet-sync {__version__}\n"


def test_the_installed_command_is_this_program() -> None:
    (command,) = entry_points(group="console_scripts", name="py-readme-snippet-sync")

    assert command.load() is main


def test_the_module_runs_as_a_program(readme: Path) -> None:
    done = subprocess.run(
        [sys.executable, "-m", "py_readme_snippet_sync", "check", str(readme)],
        capture_output=True,
        text=True,
        check=False,
    )

    assert (done.returncode, done.stdout) == (1, "")
    assert done.stderr.endswith("1 of 1 blocks out of sync\n")
