import sqlite3
from pathlib import Path

from teleprompter_1 import source_for
from teleprompter_1.sources import load_plugin

EXAMPLES = Path(__file__).resolve().parent.parent / "examples"


def test_gettysburg_sample():
    s = source_for(EXAMPLES / "gettysburg.md").load()
    assert len(s.rows) == 5 and s.rows[2].heading == "The Gettysburg Address / The dedication"
    assert "\n" not in s.rows[0].text  # wrapped Markdown lines are joined


def test_sqlite_example(tmp_path):
    db = tmp_path / "talk.db"
    with sqlite3.connect(db) as c:
        c.execute("CREATE TABLE lines (text TEXT, tag TEXT)")
        c.executemany("INSERT INTO lines VALUES (?, ?)", [("Hello.", ""), ("", ""), ("Bye.", "draft")])
    s = load_plugin(f"{EXAMPLES / 'sqlite_source.py'}:SqliteSource", [str(db)]).load()
    assert [(r.text, r.heading, r.tag, r.ref) for r in s.rows] == [("Hello.", "", "", 1), ("Bye.", "", "draft", 3)]
