# Architecture

`py-readme-snippet-sync` compares or fills the snippet blocks of one Markdown file. It uses only
the Python standard library.

## Modules

| Module | Responsibility |
| ------ | -------------- |
| `regions` | `extract_region`: reads a source file and returns the lines of one marked region. |
| `blocks` | `read_snippet_blocks`: finds the snippet blocks of a list of Markdown lines. It does no I/O. |
| `core` | `check_readme` and `sync_readme`: join both, compare, and rewrite the README. |
| `errors` | `PyReadmeSnippetSyncError` and one class for each failure, with `code`, `file` and `line`. |
| `cli` | The command: arguments, messages on standard error and exit codes 0, 1 and 2. |

## Markdown

`blocks` follows the fences of CommonMark, because a line that looks like a snippet block can be
text inside another code block. It knows both fence characters, longer fences, lists and quotes. It
is not a full Markdown parser: HTML blocks are read as normal text.

The info string is `[language] snippet path=<file> region=<name>`. The language comes first so that
sites that show the README still highlight the code. Any other attribute, a repeated one or a
missing one is an error, and so is an absolute path.

## Regions

A marker is a comment alone on its line: `>>> region <name>` opens and `<<< region <name>` closes.
A name opened twice in a file is an error, because the choice would be silent.

The region loses its shared indentation, its outer blank lines and the markers nested in it, so a
method or a part of a function can be shown as it is.

## Rewriting

1. Read the README once, keeping the ending of each line.
2. Find every block, then read every region. An error at this point leaves the file untouched.
3. Build the new text from the original lines and the new contents, in one pass. Positions always
   refer to the original lines, so blocks can grow or shrink freely.
4. Write the file only if the text changed.

New lines take the line ending of the block they belong to. A region with a line that would close
the block is refused, because the result would not be the same Markdown.

The write is not atomic: an interruption in the middle of it can leave a partial README, which is
expected to be under version control.

## Tests

The tests cover each module, the command, and this repository's own README: its block is checked
with the tool and its sample output is compared with the real one.
