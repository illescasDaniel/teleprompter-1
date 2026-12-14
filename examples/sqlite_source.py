"""A custom teleprompter-1 source: rows from a SQLite table.

  teleprompter-1 --source examples/sqlite_source.py:SqliteSource talk.db lines

The table needs a `text` column; `heading` and `tag` are used when present. Rows come in rowid order, and the rowid
is the ref, so the open page keeps its place when rows are edited, added or deleted.
"""
from __future__ import annotations

import sqlite3

from teleprompter_1 import FileSource, Row, Script


class SqliteSource(FileSource):  # FileSource: the version is the database file's modification time
    def __init__(self, path: str, table: str = "lines"):
        super().__init__(path, title=table)
        self.table = table

    def load(self) -> Script:
        with sqlite3.connect(f"file:{self.path}?mode=ro", uri=True) as db:
            db.row_factory = sqlite3.Row
            cols = {c[1] for c in db.execute(f'PRAGMA table_info("{self.table}")')}
            pick = ", ".join(c if c in cols else f"'' AS {c}" for c in ("text", "heading", "tag"))
            rows = db.execute(f'SELECT rowid, {pick} FROM "{self.table}" ORDER BY rowid').fetchall()
        return Script(self.title, [Row(r["text"], r["heading"] or "", r["tag"] or "", r["rowid"])
                                   for r in rows if r["text"]])
