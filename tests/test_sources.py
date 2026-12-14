import json
import os
from pathlib import Path

import pytest

from teleprompter_1 import CsvSource, JsonSource, Row, TextSource, parse_text, source_for
from teleprompter_1.sources import load_plugin


def texts(script):
    return [r.text for r in script.rows]


def test_paragraphs_are_rows_without_separators():
    s = parse_text("One two.\nStill one.\n\n\nThree four.\n", "t")
    assert texts(s) == ["One two.\nStill one.", "Three four."]
    assert [r.ref for r in s.rows] == [1, 5]
    assert s.title == "t"


def test_separators_keep_blank_lines_inside_a_row():
    s = parse_text("First para.\n\nSecond para.\n---\nNext row.\n")
    assert texts(s) == ["First para.\n\nSecond para.", "Next row."]


def test_headings_label_the_rows_and_nest():
    md = "# Intro\nHello there.\n\n## Part A\nA text.\n\n# Outro\n## Bye\nBye text.\n"
    s = parse_text(md)
    assert [(r.heading, r.text) for r in s.rows] == [
        ("Intro", "Hello there."), ("Intro / Part A", "A text."), ("Outro / Bye", "Bye text.")]


def test_skipped_heading_level_and_empty_sections():
    s = parse_text("## Only level two\n\n# Empty\n# Full\nWords.")
    assert [(r.heading, r.text) for r in s.rows] == [("Full", "Words.")]
    assert parse_text("### Deep\nx").rows[0].heading == "Deep"


def test_crlf_and_trailing_spaces():
    assert texts(parse_text("a  \r\nb\r\n\r\nc")) == ["a\nb", "c"]


def test_text_source_and_version(tmp_path):
    p = tmp_path / "talk.md"
    p.write_text("Hi.\n", encoding="utf-8")
    src = source_for(p)
    assert isinstance(src, TextSource)
    assert src.load().title == "talk" and texts(src.load()) == ["Hi."]
    v = src.version()
    os.utime(p, ns=(1, 1))
    assert src.version() != v


def test_json_source_forms(tmp_path):
    p = tmp_path / "s.json"
    p.write_text(json.dumps(["One.", {"text": "Two.", "heading": "H", "tag": "draft", "ref": "x"}]))
    s = source_for(p).load()
    assert isinstance(source_for(p), JsonSource)
    assert s.rows == [Row("One.", ref=1), Row("Two.", "H", "draft", "x")]
    p.write_text(json.dumps({"title": "Show", "rows": ["A"]}))
    assert source_for(p).load().title == "Show"
    p.write_text(json.dumps({"rows": [{"heading": "no text"}]}))
    with pytest.raises(ValueError):
        source_for(p).load()


def test_csv_source(tmp_path):
    p = tmp_path / "s.csv"
    p.write_text("Heading,Text,Tag\nIntro,Hello,\nIntro,,\nEnd,\"Bye,\nnow\",draft\n", encoding="utf-8")
    src = source_for(p)
    assert isinstance(src, CsvSource)
    assert src.load().rows == [Row("Hello", "Intro", "", 2), Row("Bye,\nnow", "End", "draft", 4)]
    p.write_text("a,b\n1,2\n")
    with pytest.raises(ValueError, match="no 'text' column"):
        src.load()


def test_plugin_from_file(tmp_path):
    plugin = tmp_path / "my_source.py"
    plugin.write_text(
        "from teleprompter_1 import Row, Script\n"
        "class Mine:\n"
        "    def __init__(self, word, times='2'):\n"
        "        self.word, self.times = word, int(times)\n"
        "    def load(self):\n"
        "        return Script('mine', [Row(self.word)] * self.times)\n"
        "not_a_source = lambda: 42\n")
    src = load_plugin(f"{plugin}:Mine", ["hey", "3"])
    assert texts(src.load()) == ["hey"] * 3
    with pytest.raises(ValueError, match="no load"):
        load_plugin(f"{plugin}:not_a_source", [])
    with pytest.raises(ValueError, match="has no"):
        load_plugin(f"{plugin}:Missing", [])
    with pytest.raises(ValueError, match="expected"):
        load_plugin("nocolon", [])


def test_plugin_from_module():
    src = load_plugin("teleprompter_1.sources:TextSource", [str(Path(__file__))])
    assert isinstance(src, TextSource)


def test_markdown_joins_wrapped_lines():
    md = "One line\nwrapped here.  \nHard break.\\\nAnd another.\n\nNext para."
    s = parse_text(md, markdown=True)
    assert texts(s) == ["One line wrapped here.\nHard break.\nAnd another.", "Next para."]
    s = parse_text("A\nb\n\nc\n---\nd", markdown=True)
    assert texts(s) == ["A b\n\nc", "d"]
    assert texts(parse_text("A\nb")) == ["A\nb"]


def test_crlf_inside_cells_and_json(tmp_path):
    p = tmp_path / "s.csv"
    p.write_bytes(b'text\r\n"a\r\nb"\r\n')
    assert texts(source_for(p).load()) == ["a\nb"]
    j = tmp_path / "s.json"
    j.write_text('["x\\r\\ny", {"text": "z\\rw"}]')
    assert texts(source_for(j).load()) == ["x\ny", "z\nw"]
