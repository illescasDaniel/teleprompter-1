"""Script sources: where the teleprompter gets its rows from.

A source is any object with ``load() -> Script``. It may also have ``version() -> str | None``: a cheap token that
changes when the script changes (a file's modification time, say). The page polls every 2 seconds; when ``version()``
is missing or returns ``None``, the server loads the script on every poll and compares the content instead.

Built in: :class:`TextSource` (plain text or Markdown), :class:`JsonSource` and :class:`CsvSource`. Anything else (a
spreadsheet, a database, a web API) is a small class of your own; see the README.
"""

from __future__ import annotations

import csv
import importlib
import importlib.util
import json
import os
import re
import sys
from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any, Callable, Protocol, Union, runtime_checkable

Ref = Union[str, int, None]


@dataclass
class Row:
    """One screen of the teleprompter.

    text: what to read. A single newline adds a short pause, a blank line a longer one.
    heading: shown small above the text (a section name, a scene).
    tag: a short badge on the right of the header ("draft", "needs a check").
    ref: a stable id for the row. After the script changes, the page stays on the row with the same ref; with numeric
        refs (line numbers, say) it moves to the next one if that row is gone. Without refs it keeps its position.
    """

    text: str
    heading: str = ""
    tag: str = ""
    ref: Ref = None


@dataclass
class Script:
    title: str = ""
    rows: list[Row] = field(default_factory=list)

    def to_json(self) -> dict[str, Any]:
        return {"title": self.title, "rows": [asdict(r) for r in self.rows]}


@runtime_checkable
class Source(Protocol):
    def load(self) -> Script: ...


class FileSource:
    """Base for sources read from one file: the version is the file's modification time."""

    def __init__(self, path: str | os.PathLike[str], title: str | None = None):
        self.path = Path(path)
        self.title = title if title is not None else self.path.stem

    def version(self) -> str:
        return str(self.path.stat().st_mtime_ns)

    def load(self) -> Script:
        raise NotImplementedError


_HEADING = re.compile(r"^(#{1,6})\s+(.*?)\s*#*\s*$")
_RULE = re.compile(r"^\s*(-{3,}|\*{3,}|_{3,})\s*$")


def parse_text(text: str, title: str = "", markdown: bool = False) -> Script:
    """Split plain text or Markdown into rows.

    Markdown headings (``#`` .. ``######``) are not read aloud: they become the heading of the rows under them
    (nested levels joined with " / ") and start a new row. A line of ``---`` (or ``***``, ``___``) also starts a new
    row. If the text has no such separator lines, every paragraph (blank-line separated) is its own row; with
    separators, blank lines inside a row are kept as paragraph pauses. Each row's ref is its first line number.

    A single line break is a short pause in plain text. With ``markdown=True`` it is a space (a wrapped line), as in
    Markdown; end a line with two spaces or a backslash for a pause there.
    """
    lines = text.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    separated = any(_RULE.match(ln) for ln in lines)
    stack: list[str] = []
    rows: list[Row] = []
    buf: list[str] = []
    start = 0

    def flush() -> None:
        out = ""
        for i, ln in enumerate(buf):
            hard = ln.endswith(("  ", "\\"))
            ln = ln.rstrip().removesuffix("\\").rstrip() if markdown else ln.rstrip()
            out += ln
            if i < len(buf) - 1:
                nxt_blank = not buf[i + 1].strip()
                out += "\n" if not markdown or hard or nxt_blank or not ln else " "
        body = out.strip("\n")
        if body.strip():
            rows.append(Row(text=body.strip(), heading=" / ".join(h for h in stack if h), ref=start))
        buf.clear()

    for n, line in enumerate(lines, start=1):
        m = _HEADING.match(line)
        if m:
            flush()
            level = len(m.group(1))
            del stack[level - 1:]
            stack.extend([""] * (level - 1 - len(stack)))
            stack.append(m.group(2))
            continue
        if _RULE.match(line):
            flush()
            continue
        if not separated and not line.strip():
            flush()
            continue
        if not buf:
            if not line.strip():
                continue
            start = n
        buf.append(line)
    flush()
    return Script(title=title, rows=rows)


class TextSource(FileSource):
    """A plain text or Markdown file (see :func:`parse_text` for how it is split into rows)."""

    def load(self) -> Script:
        md = self.path.suffix.lower() in (".md", ".markdown")
        return parse_text(self.path.read_text(encoding="utf-8"), self.title, markdown=md)


def _nl(s: str) -> str:  # Windows and old Mac line breaks -> \n
    return s.replace("\r\n", "\n").replace("\r", "\n")


def _row(obj: Any, ref: Ref) -> Row:
    if isinstance(obj, str):
        return Row(text=_nl(obj), ref=ref)
    if not isinstance(obj, dict) or not isinstance(obj.get("text"), str):
        raise ValueError(f"row {ref}: expected a string or an object with a 'text' string, got {obj!r}")
    r = obj.get("ref", ref)
    return Row(text=_nl(obj["text"]), heading=str(obj.get("heading") or ""), tag=str(obj.get("tag") or ""),
               ref=r if isinstance(r, (str, int)) and not isinstance(r, bool) else ref)


class JsonSource(FileSource):
    """A JSON file: a list of rows, or ``{"title": ..., "rows": [...]}``. A row is a string or
    ``{"text": ..., "heading": ..., "tag": ..., "ref": ...}`` (only ``text`` is required)."""

    def load(self) -> Script:
        data = json.loads(self.path.read_text(encoding="utf-8"))
        title = self.title
        if isinstance(data, dict):
            title = str(data.get("title") or title)
            data = data.get("rows")
        if not isinstance(data, list):
            raise ValueError(f"{self.path}: expected a list of rows or an object with a 'rows' list")
        return Script(title=title, rows=[_row(x, i + 1) for i, x in enumerate(data)])


class CsvSource(FileSource):
    """A CSV file with a header row. The ``text`` column is required; ``heading``, ``tag`` and ``ref`` are optional
    (column names are case-insensitive). Rows with empty text are skipped; the ref defaults to the line number."""

    def load(self) -> Script:
        with self.path.open(newline="", encoding="utf-8-sig") as f:
            reader = csv.reader(f)
            head = [h.strip().lower() for h in next(reader, [])]
            if "text" not in head:
                raise ValueError(f"{self.path}: no 'text' column (found: {', '.join(head) or 'nothing'})")
            col = {h: i for i, h in enumerate(head)}

            def cell(r: list[str], name: str) -> str:
                i = col.get(name)
                return _nl(r[i]).strip() if i is not None and i < len(r) else ""

            rows = []
            for n, r in enumerate(reader, start=2):
                text = cell(r, "text")
                if text:
                    rows.append(Row(text=text, heading=cell(r, "heading"), tag=cell(r, "tag"),
                                    ref=cell(r, "ref") or n))
        return Script(title=self.title, rows=rows)


SUFFIXES: dict[str, Callable[[Path], Source]] = {
    ".txt": TextSource, ".md": TextSource, ".markdown": TextSource, ".text": TextSource,
    ".json": JsonSource, ".csv": CsvSource,
}


def source_for(path: str | os.PathLike[str]) -> Source:
    """The built-in source for a file, by extension (unknown extensions are read as plain text)."""
    p = Path(path)
    return SUFFIXES.get(p.suffix.lower(), TextSource)(p)


def load_plugin(spec: str, args: list[str]) -> Source:
    """Build a custom source from ``module:attr`` or ``path/to/file.py:attr``.

    ``attr`` is called with the remaining command-line arguments (strings) and must return a source (an object with
    ``load()``). A class whose ``__init__`` takes those arguments works as is.
    """
    target, sep, attr = spec.rpartition(":")
    if not sep or not target or not attr:
        raise ValueError(f"--source {spec!r}: expected module:name or path/to/file.py:name")
    if target.endswith(".py") or os.sep in target or "/" in target:
        path = Path(target).resolve()
        if not path.is_file():
            raise ValueError(f"--source {spec!r}: no such file {path}")
        name = f"teleprompter_plugin_{path.stem}"
        spec_ = importlib.util.spec_from_file_location(name, path)
        if spec_ is None or spec_.loader is None:
            raise ValueError(f"--source {spec!r}: cannot import {path}")
        module = importlib.util.module_from_spec(spec_)
        sys.modules[name] = module
        spec_.loader.exec_module(module)
    else:
        module = importlib.import_module(target)
    factory = getattr(module, attr, None)
    if factory is None:
        raise ValueError(f"--source {spec!r}: {target} has no {attr!r}")
    source = factory(*args)
    if not callable(getattr(source, "load", None)):
        raise ValueError(f"--source {spec!r}: {attr}(...) returned {type(source).__name__}, which has no load()")
    return source
