#!/usr/bin/env python3
"""Module entry point for ``python -m py_readme_snippet_sync``."""

from __future__ import annotations

from .cli import main

if __name__ == "__main__":
    raise SystemExit(main())
