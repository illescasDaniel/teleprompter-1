# Script sources

The page shows a `Script`: a title and a list of `Row`s.

| Row field | Meaning |
|---|---|
| `text` | What to read. A line break adds a short pause, a blank line a longer one. |
| `heading` | Shown small in the header (a section, a scene). Optional. |
| `tag` | A short badge on the right of the header ("draft"). Optional. |
| `ref` | A stable id (string or integer). After an edit the page stays on the row with the same ref; with integer refs, if that row is gone, it moves to the next one. Without refs it keeps its position. |

## Built in

`teleprompter-1 FILE` picks a source by extension (`source_for(path)` in Python):

- `TextSource` (`.md`, `.markdown`, `.txt`, anything else): see `parse_text`. Rows are paragraphs, or `---`
  separated blocks if the file has any `---` line. `#` headings label the rows under them (nested ones joined with
  " / ") and start a new row. Markdown files join wrapped lines (end a line with two spaces or `\` for a pause
  there); text files keep each line break as a pause. The ref is the row's first line number.
- `JsonSource` (`.json`): a list of rows, or `{"title": ..., "rows": [...]}`; a row is a string or an object with
  `text` and optionally `heading`, `tag`, `ref`.
- `CsvSource` (`.csv`): a header row with a `text` column and optionally `heading`, `tag`, `ref`
  (case-insensitive). Empty rows are skipped; the ref defaults to the line number.

All three take the file name (without extension) as the title and the file's modification time as the version.

## Your own

```python
from teleprompter_1 import Row, Script, serve

class Talk:
    def load(self) -> Script:              # called when the page asks and the version changed
        return Script("My talk", [Row("Hello!", heading="Intro", ref=1)])

    def version(self) -> str | None:        # optional: a cheap token that changes with the content
        return None                         # None (or no method): load() every 2 s and compare the result

serve(Talk(), host="0.0.0.0", port=8766)
```

From the command line, `--source path/to/file.py:Name` or `--source package.module:Name` calls `Name(*args)` with the
remaining arguments as strings and serves what it returns:

```bash
teleprompter-1 --source examples/sqlite_source.py:SqliteSource talk.db lines
```

`FileSource(path, title=None)` is a handy base for one file: it sets `self.path`, `self.title` (the file name) and
`version()` (the modification time). If `load()` raises (a file half saved, a locked database), the page keeps
showing what it had and retries 2 seconds later.

`make_server(source, host, port)` returns the server without starting it, for embedding or tests (port 0 picks a free
port).
