"""The HTTP server: the page, its fonts, the HDR punctuation images and ``/api/script`` from a source."""

from __future__ import annotations

import hashlib
import json
import socket
import struct
import subprocess
import threading
import zlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from importlib.resources import files

from .sources import Source

STATIC = files("teleprompter_1") / "static"
FILES = {
    "/": ("index.html", "text/html; charset=utf-8"),
    "/index.html": ("index.html", "text/html; charset=utf-8"),
    "/font.ttf": ("fonts/AtkinsonHyperlegibleNext[wght].ttf", "font/ttf"),
    "/font-mono.ttf": ("fonts/AtkinsonHyperlegibleMono[wght].ttf", "font/ttf"),
    "/font-dyslexic.woff2": ("fonts/OpenDyslexic-Regular.woff2", "font/woff2"),
    "/font-dyslexic-bold.woff2": ("fonts/OpenDyslexic-Bold.woff2", "font/woff2"),
}

# HDR punctuation colours: a linear sRGB colour, scaled so its brightest channel reaches HDR_NITS (SDR white is about
# 203 nits), written as a tiny 16-bit PQ / BT.2020 PNG tagged with a cICP chunk. The page paints the marks with it
# (background-clip: text), so an HDR screen shows them brighter than white; SDR screens show them tone-mapped.
HDR_NITS = 1000
HDR_COLOURS = {"comma": (1.0, 0.26, 0.0), "colon": (0.02, 0.21, 1.0), "stop": (1.0, 0.01, 0.006)}
SRGB_TO_2020 = ((0.6274, 0.3293, 0.0433), (0.0691, 0.9195, 0.0114), (0.0164, 0.0880, 0.8956))


def pq(nits: float) -> float:
    """SMPTE ST 2084 (PQ) encoding of an absolute luminance, 0..1."""
    m1, m2, c1, c2, c3 = 2610 / 16384, 2523 / 4096 * 128, 3424 / 4096, 2413 / 4096 * 32, 2392 / 4096 * 32
    y = max(nits, 0.0) / 10000
    return ((c1 + c2 * y ** m1) / (1 + c3 * y ** m1)) ** m2


def hdr_png(rgb: tuple[float, float, float], size: int = 4, nits: float = HDR_NITS) -> bytes:
    lin = [sum(m * c for m, c in zip(row, rgb)) for row in SRGB_TO_2020]
    peak = max(lin)
    px = struct.pack(">3H", *(round(pq(v / peak * nits) * 65535) for v in lin))
    raw = b"".join(b"\0" + px * size for _ in range(size))

    def chunk(kind: bytes, data: bytes) -> bytes:
        return struct.pack(">I", len(data)) + kind + data + struct.pack(">I", zlib.crc32(kind + data))
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", struct.pack(">IIBBBBB", size, size, 16, 2, 0, 0, 0))
            + chunk(b"cICP", bytes([9, 16, 0, 1]))  # BT.2020 primaries, PQ transfer, RGB, full range
            + chunk(b"IDAT", zlib.compress(raw)) + chunk(b"IEND", b""))


HDR_PNGS = {f"/hdr/{name}.png": hdr_png(rgb) for name, rgb in HDR_COLOURS.items()}


class _Feed:
    """Turns a source into the JSON the page polls, loading it again only when it changed."""

    def __init__(self, source: Source):
        self.source = source
        self.lock = threading.Lock()
        self.token: object = object()
        self.body = b""

    def get(self) -> bytes:
        with self.lock:
            version_fn = getattr(self.source, "version", None)
            token = version_fn() if callable(version_fn) else None
            if token is not None and token == self.token:
                return self.body
            data = self.source.load().to_json()
            payload = json.dumps(data, ensure_ascii=False, sort_keys=True).encode()
            data["version"] = str(token) if token is not None else hashlib.sha1(payload).hexdigest()
            self.body = json.dumps(data, ensure_ascii=False).encode()
            self.token = token if token is not None else object()
            return self.body


def make_server(source: Source, host: str = "0.0.0.0", port: int = 8766) -> ThreadingHTTPServer:
    """An HTTP server for ``source`` (not started: call ``serve_forever()``). Port 0 picks a free port."""
    feed = _Feed(source)

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, format: str, *args: object) -> None:  # quiet
            pass

        def send(self, code: int, body: bytes, ctype: str) -> None:
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self) -> None:
            path = self.path.split("?", 1)[0]
            if path in FILES:
                name, ctype = FILES[path]
                return self.send(200, (STATIC / name).read_bytes(), ctype)
            if path in HDR_PNGS:
                return self.send(200, HDR_PNGS[path], "image/png")
            if path == "/api/script":
                try:
                    return self.send(200, feed.get(), "application/json")
                except Exception as e:  # a file mid-save, a locked file, ...: the page keeps what it has
                    return self.send(503, json.dumps({"error": str(e)}).encode(), "application/json")
            self.send(404, b"not found", "text/plain")

    return ThreadingHTTPServer((host, port), Handler)


def lan_ips() -> list[str]:
    try:
        out = subprocess.run(["ip", "-4", "-o", "addr", "show", "scope", "global"],
                             capture_output=True, text=True, timeout=3).stdout
        ips = [line.split()[3].split("/")[0] for line in out.splitlines()]
        if ips:
            return ips
    except (OSError, subprocess.SubprocessError, IndexError):
        pass
    try:
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
            s.connect(("192.0.2.1", 9))  # no packet is sent; this only picks the outgoing interface
            return [s.getsockname()[0]]
    except OSError:
        return []


def serve(source: Source, host: str = "0.0.0.0", port: int = 8766, *, quiet: bool = False) -> None:
    """Serve ``source`` until Ctrl+C. ``host="0.0.0.0"`` (default) makes the page reachable from the whole local
    network, with no password; use ``"127.0.0.1"`` for this computer only."""
    srv = make_server(source, host, port)
    if not quiet:
        script = source.load()
        print(f"Teleprompter: {len(script.rows)} rows" + (f" of {script.title}" if script.title else ""))
        print(f"  this computer:  http://localhost:{srv.server_port}/")
        if host == "0.0.0.0":
            for ip in lan_ips():
                print(f"  network:        http://{ip}:{srv.server_port}/")
        print("Ctrl+C to stop.", flush=True)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        if not quiet:
            print()
    finally:
        srv.server_close()
