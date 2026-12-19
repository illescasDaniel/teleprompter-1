"""Record the README demo (assets/normal.gif) and, optionally, a 4K60 MP4 of the same take.

Not part of the package or its tests: a one-off tool for the README. Plays the second row (four sentences) of
examples/gettysburg.md in Normal mode (150 wpm, no countdown) for 10 s. Time in the page is virtual
(scripts/virtual_time.js replaces performance.now, timers and requestAnimationFrame), so every frame
is exactly 1/60 s later than the last however slow the screenshots are, and the pacing is real time.

  uv run --with playwright python scripts/demo_video.py                     # -> assets/normal.gif
  uv run --with playwright python scripts/demo_video.py --mp4 ~/Videos/teleprompter-1-demo.mp4

Needs `playwright install chromium` once, and ffmpeg on PATH.
"""
import argparse
import subprocess
import tempfile
import threading
from pathlib import Path

from playwright.sync_api import sync_playwright

from teleprompter_1 import make_server, source_for

ROOT = Path(__file__).resolve().parent.parent
FPS, SECS, IDLE = 60, 10.0, 0.8  # frame rate, length, still time before Play (s)


def record(frames: Path) -> None:
    srv = make_server(source_for(ROOT / "examples" / "gettysburg.md"), "127.0.0.1", 0)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    with sync_playwright() as p:
        browser = p.chromium.launch()
        ctx = browser.new_context(viewport={"width": 1920, "height": 1080}, device_scale_factor=2)
        ctx.add_init_script("""for (const [k, v] of Object.entries({Mode: 'normal', Countdown: '0', Wpm: '150',
            Font: 'auto', Continue: '0', Phrases: '1', Italics: '1'})) localStorage.setItem('teleprompter' + k, v);""")
        ctx.add_init_script(path=str(ROOT / "scripts" / "virtual_time.js"))
        page = ctx.new_page()
        page.on("console", lambda m: m.type == "error" and print("console:", m.text))
        page.goto(f"http://127.0.0.1:{srv.server_port}/#2")  # row 2: four sentences, so the outlines alternate
        page.evaluate("document.fonts.ready")
        for _ in range(10):  # let the first /api/script fetch and the auto-fit settle
            page.evaluate("__advance(200)")
            page.wait_for_timeout(200)
        page.mouse.move(-10, -10)
        for i in range(int(SECS * FPS)):
            if i == int(IDLE * FPS):
                page.keyboard.press("p")
            page.evaluate(f"__advance({1000 / FPS})")
            page.screenshot(path=frames / f"{i:04d}.png")
        browser.close()
    srv.shutdown()


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--gif", type=Path, default=ROOT / "assets" / "normal.gif")
    ap.add_argument("--mp4", type=Path, help="also write a 3840x2160 60 fps H.264 MP4 here")
    args = ap.parse_args()
    with tempfile.TemporaryDirectory() as tmp:
        frames = Path(tmp)
        record(frames)
        src = ["ffmpeg", "-loglevel", "error", "-y", "-framerate", str(FPS), "-i", str(frames / "%04d.png")]
        # 50 fps = 2 cs per frame (GIF delays are whole centiseconds); flat colours, so no dither
        subprocess.run(src + ["-filter_complex", "fps=50,scale=1440:-1:flags=lanczos,split[a][b];"
                              "[a]palettegen=max_colors=128:stats_mode=full[p];[b][p]paletteuse=dither=none",
                              "-loop", "0", str(args.gif)], check=True)
        print("wrote", args.gif)
        if args.mp4:
            subprocess.run(src + ["-c:v", "libx264", "-preset", "slow", "-crf", "16", "-pix_fmt", "yuv420p",
                                  "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
                                  "-movflags", "+faststart", str(args.mp4)], check=True)
            print("wrote", args.mp4)


if __name__ == "__main__":
    main()
