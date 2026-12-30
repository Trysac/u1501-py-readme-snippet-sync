# trysac-py-readme-snippet-sync

[![Python 3.11+](https://img.shields.io/badge/python-3.11%20%7C%203.12%20%7C%203.13-blue)](https://www.python.org/)

Keep the code examples of a README equal to the source files they come from.

`py-readme-snippet-sync` fills marked code blocks of a Markdown file with marked regions of your
source files. `sync` rewrites the file; `check` only reports the differences and exits with 1, so
CI fails when an example is out of date. It needs Python 3.11 or later and has no dependencies.

## Installation

The package is not on PyPI. Install it from the repository:

```bash
python -m pip install git+https://github.com/Trysac/u1501-py-readme-snippet-sync
```

## Usage

Mark a region in a source file with two comments:

```python
# >>> region area
def area(width: float, height: float) -> float:
    return width * height


# <<< region area
```

In the README, open a code block with the language you want, the word `snippet`, the path of the
file relative to the README, and the name of the region:

````markdown
```python snippet path=src/shapes.py region=area
```
````

Then run:

```bash
py-readme-snippet-sync sync README.md
py-readme-snippet-sync check README.md
```

This block is kept that way, from [examples/greeting.py](examples/greeting.py):

```python snippet path=examples/greeting.py region=greet
def greet(name: str) -> str:
    """Return a greeting."""
    return f"Hello, {name}!"
```

If someone edits the block, or the function, `check` shows what differs:

```console
$ py-readme-snippet-sync check README.md
README.md:49: differs from examples/greeting.py region greet
--- README.md
+++ examples/greeting.py region greet
@@ -1,3 +1,3 @@
 def greet(name: str) -> str:
     """Return a greeting."""
-    return "Hello, " + name
+    return f"Hello, {name}!"
README.md: 1 of 1 blocks out of sync
```

| Exit code | Meaning |
| --------- | ------- |
| 0 | `sync` finished, or `check` found every block up to date. |
| 1 | `check` found at least one block that differs. |
| 2 | Wrong usage, or an error: a missing file, a missing, repeated or unclosed region, a malformed block. |

Every message goes to standard error. Errors start with the file and the line.

## Rules

- Region markers work in comments that start with `#`, `//`, `--`, `;`, `%`, `/*` or `<!--`. The
  marker must be alone on its line.
- The indentation that all lines of a region share, blank lines at its start and end, and the
  markers of other regions inside it are left out.
- Quote a value that has spaces: `path="my docs/example.py"`.
- If the region contains a line of three backticks, open the block with four.
- A snippet block must start its line, indented by at most three spaces. Blocks inside lists or
  quotes are rejected with an error, not skipped.
- `sync` keeps the line endings of the README, and writes it only when a block changes. If any
  block has an error, nothing is written.
- Files must be UTF-8. The tool does not run the examples.

## In CI

```yaml
- run: python -m pip install git+https://github.com/Trysac/u1501-py-readme-snippet-sync
- run: py-readme-snippet-sync check README.md
```

## From Python

`sync_readme(path)` returns the number of blocks found and changed. `check_readme(path)` returns
the blocks found and one `Drift` for each difference, with the expected and the current lines. All
errors derive from `PyReadmeSnippetSyncError` and carry `code`, `file` and `line`.

## Documentation

- [Architecture](docs/ARCHITECTURE.md): modules and design.
- [Security](docs/SECURITY.md): what the tool reads and writes.

## License

[MIT](LICENSE)
