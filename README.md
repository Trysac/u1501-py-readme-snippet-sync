# py-readme-snippet-sync

[![PyPI version](https://img.shields.io/pypi/v/trysac-py-readme-snippet-sync)](https://pypi.org/project/trysac-py-readme-snippet-sync/)
[![License: MIT](https://img.shields.io/pypi/l/trysac-py-readme-snippet-sync)](LICENSE)
[![CI](https://github.com/Trysac/u1501-py-readme-snippet-sync/actions/workflows/ci.yml/badge.svg)](https://github.com/Trysac/u1501-py-readme-snippet-sync/actions/workflows/ci.yml)

CLI that keeps the code blocks of a README in sync with marked regions of the source files and fails the CI when they drift

## Problem

Describe in two or three sentences the concrete problem this utility solves, who hits it, and what
they do today without it. Replace this paragraph when the first real feature lands.

## Install

```sh
pip install trysac-py-readme-snippet-sync
# or
uv add trysac-py-readme-snippet-sync
```

Requires Python 3.11 or newer. No runtime dependencies.

## Usage

```python
import py_readme_snippet_sync

# normalize() trims surrounding whitespace and lower-cases the text.
print(py_readme_snippet_sync.normalize("  Hello World "))  # -> "hello world"

# Blank input is rejected explicitly instead of returning an empty string.
try:
    py_readme_snippet_sync.normalize("   ")
except ValueError as exc:
    print(f"rejected: {exc}")
```

## Documentation

- [Architecture](docs/ARCHITECTURE.md) and [decisions](docs/decisions/)
- [Testing](docs/TESTING.md) and [security](docs/SECURITY.md)
- [Project record](docs/PROJECT.md) and [stack](docs/STACK.md)
- [Changelog](CHANGELOG.md) and [contributing guide](CONTRIBUTING.md)

## How to verify

Run `make ci` from the repository root. It runs the same gate as the factory and CI, and it must pass before a pull request.

## License

[MIT](LICENSE) (c) 2026 Miguel Gomez
