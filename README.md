<p align="center"><img src="assets/icon.svg" width="112" alt="teleprompter-1 icon: a screen with the current word in a gold box filling up with yellow"></p>

<h1 align="center">teleprompter-1</h1>

<p align="center">
  <a href="https://pypi.org/project/teleprompter-1/"><img src="https://img.shields.io/pypi/v/teleprompter-1" alt="PyPI version"></a>
  <a href="https://pypi.org/project/teleprompter-1/"><img src="https://img.shields.io/pypi/pyversions/teleprompter-1" alt="Python versions"></a>
  <a href="https://github.com/illescasDaniel/teleprompter-1/actions/workflows/ci.yml"><img src="https://github.com/illescasDaniel/teleprompter-1/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
</p>

A full-screen **teleprompter in the browser**, served on your local network: put the script on a tablet or phone under
the camera and read it at speaking pace. It highlights the words one by one, timing each by **how long it takes to
say** (syllables, short words faster, pauses after punctuation), and the current word **fills up like a glass** over
its time, so you can see how long to hold it. The script can come from **any source**: a Markdown, text, JSON or CSV
file, or a few lines of Python of your own (a spreadsheet, a database, an API). Save the file and the open page
updates in place. No dependencies beyond Python.

<p align="center"><img src="assets/normal.gif" width="720" alt="Normal mode playing at 150 wpm: each sentence outlined in its own colour (teal, violet, slate), conjunctions such as and, or, so in italics, the current word in a gold box filling up with yellow over the time it takes to say, read words dim behind it, commas in orange and full stops in red"></p>

## How it works

<p align="center"><img src="assets/how-it-works.svg" alt="Source (file or your own class) → teleprompter-1 server → any browser on the local network, which polls for edits"></p>

Text version: a **source** turns your script into rows → the **teleprompter-1** server (Python standard library only)
serves the page, its fonts and `/api/script` → **any browser** on the network shows one row at a time and polls every
2 seconds, so a saved edit shows up where you are.

## Quick start

```bash
pip install teleprompter-1        # or run it without installing: uvx teleprompter-1 script.md
teleprompter-1 examples/gettysburg.md
```

Open the printed `network:` address on the device you read from. Press **P** to play (after a 5 s countdown), click
a word to start from it, **[** / **]** to change the speed, **←** / **→** for the previous / next row, **F** for full
screen.

| Script file | Rows |
|---|---|
| `.md`, `.txt` | One per paragraph; or, if the file has `---` lines, one per `---`-separated block. Markdown headings (`#`, `##`) are not read: they label the rows under them. In `.md` wrapped lines are joined; in `.txt` a line break is a short pause. |
| `.json` | `["First row.", "Second row."]` or `{"title": "...", "rows": [{"text": "...", "heading": "...", "tag": "..."}]}` |
| `.csv` | A `text` column, optional `heading` and `tag` columns. |

## Your own source

A source is any object with `load()` returning a `Script`; add `version()` (for example a file's modification time) to
skip reloading when nothing changed. Point the CLI at it with `--source file.py:Name`; the remaining arguments go to
`Name(...)`:

```python
# notes_source.py: column A = section, column B = text
from openpyxl import load_workbook
from teleprompter_1 import FileSource, Row, Script

class Notes(FileSource):          # FileSource: version() = the file's modification time
    def load(self):
        ws = load_workbook(self.path, read_only=True).active
        rows = [Row(text=str(r[1]), heading=str(r[0] or ""), ref=n)
                for n, r in enumerate(ws.iter_rows(min_row=2, max_col=2, values_only=True), start=2) if r[1]]
        return Script(self.title, rows)
```

```bash
uvx --with openpyxl teleprompter-1 --source notes_source.py:Notes talk.xlsx
```

Or from Python: `teleprompter_1.serve(Notes("talk.xlsx"), port=8766)`. A complete example that reads a SQLite table is
in [examples/sqlite_source.py](examples/sqlite_source.py), and the row format is in [docs/sources.md](docs/sources.md).

## Reading modes

<p align="center"><img src="assets/focus.png" width="720" alt="Focus mode: three equal monospaced slots, 'war,' with a big orange comma, the current word 'testing' filling up in a gold box, and 'whether'"></p>

- **Scroll** (the default): big text that rolls up slowly as you read, like a TV teleprompter. A− / A+ change the
  size, and it is remembered.
- **Normal**: the whole row, sized to fit the screen (or your own size with A− / A+).
- **Focus**: the current word in the middle and ±N words around it, in equal slots (monospaced by default), so
  nothing moves.
- **Page**: groups of 2N+1 words that stay put while the highlight moves.

The font selector (or **O**) switches between Auto (Atkinson Hyperlegible in Scroll and Normal, its monospaced version in
Focus and Page), Atkinson, Atkinson Mono and [OpenDyslexic](https://opendyslexic.org), in every mode.

In Scroll and Normal, each sentence is outlined in its own colour, so you see where it starts and ends and how many there are,
and conjunctions (and, but, because, y, pero…) are in italics; the **H** and **I** keys turn them off. Punctuation is
big and coloured so the pauses stand out: commas orange, `;` and `:` blue, sentence ends red. On an HDR screen those
colours are brighter than white. Speed, mode, countdown and the other settings are saved in the
browser. All keys and settings: [docs/usage.md](docs/usage.md).

## Requirements and limits

- Python 3.10 or newer; a recent browser. Checked in Chromium; the HDR colours need a browser and screen with HDR,
  elsewhere they show as normal colours.
- By default the server listens on the whole local network (`0.0.0.0`) **with no password**; use
  `--host 127.0.0.1` on an untrusted network.
- Word timing is tuned for English (syllable counting); other languages work, with rougher timing.

## Tests

```bash
uv run pytest -q
```

They cover the built-in sources, custom source loading, the examples, the HTTP routes and the HDR PNG encoding. The
page itself was checked by hand in Chromium; the screenshots come from `scripts/screenshots.py`
and the Normal-mode GIF from `scripts/demo_video.py` (README tools only: not in the wheel, not run by the app or the tests).

## License

MIT, see [LICENSE](LICENSE). The bundled fonts are under the SIL Open Font License 1.1:
[Atkinson Hyperlegible Next and Mono](https://www.brailleinstitute.org/freefont/) by the Braille Institute
([OFL.txt](teleprompter_1/static/fonts/OFL.txt), [OFL-Mono.txt](teleprompter_1/static/fonts/OFL-Mono.txt)) and
[OpenDyslexic](https://opendyslexic.org) by Abbie Gonzalez ([OFL-OpenDyslexic.txt](teleprompter_1/static/fonts/OFL-OpenDyslexic.txt)).
