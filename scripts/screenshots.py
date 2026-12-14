"""Regenerate the README screenshots (assets/*.png) from examples/gettysburg.md.

  uv run --with playwright python scripts/screenshots.py      # needs `playwright install chromium` once
"""
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

from teleprompter_1 import make_server, source_for

ROOT = Path(__file__).resolve().parent.parent
SHOTS = [  # file, mode, words each side, row (1-based), word to pause on, fraction of that word said
    ("normal.png", "normal", 1, 2, 24, 0.55),
    ("focus.png", "focus", 1, 2, 9, 0.4),
]


def main() -> None:
    srv = make_server(source_for(ROOT / "examples" / "gettysburg.md"), "127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        page = browser.new_page(viewport={"width": 1280, "height": 720}, device_scale_factor=1)
        for name, mode, ctx, row, word, frac in SHOTS:
            page.goto(f"http://127.0.0.1:{srv.server_port}/#{row}")
            page.wait_for_function("typeof words !== 'undefined' && words.length > 0")
            page.evaluate("document.fonts.ready")
            page.evaluate(f"""() => {{
                setCountdown(0); setWpm(150); setCtx({ctx}); setMode({mode!r}); idx = {row - 1}; show();
                play({word}); pausePlayback();
                wt = {frac} * Math.max(words[wi].dur, WORD.minSec / beat()); paint();
            }}""")
            page.wait_for_timeout(300)
            page.screenshot(path=ROOT / "assets" / name)
            print("wrote", ROOT / "assets" / name)
        browser.close()
    srv.shutdown()


if __name__ == "__main__":
    main()
