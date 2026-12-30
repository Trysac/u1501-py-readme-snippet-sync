# Adopt region-marked README snippet synchronization

Status: accepted

## Context

Code examples in README files drift from the real source and no existing standard marks a region with enough precision for a small, dependency-free tool.

## Decision

Use fenced code blocks with the info string `[language] snippet path=<file> region=<name>`. The source regions are delimited by the comments `>>> region <name>` and `<<< region <name>`. `sync` rewrites the content of the blocks; `check` only reports the differences.

## Consequences

The README can be checked in CI, and sites that show it still highlight the code. The markers work in the comments of most languages: `#`, `//`, `--`, `;`, `%`, `/* */` and `<!-- -->`. They stay visible in the source files.
