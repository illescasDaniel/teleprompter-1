import json
import struct
import threading
import urllib.error
import urllib.request
import zlib

import pytest

from teleprompter_1 import Row, Script, make_server
from teleprompter_1.cli import main
from teleprompter_1.server import HDR_PNGS, hdr_png, pq


class Mutable:
    def __init__(self):
        self.script = Script("demo", [Row("Hello there.", "Intro", ref=1)])
        self.loads = 0

    def load(self):
        self.loads += 1
        return self.script


class Versioned(Mutable):
    v = "1"

    def version(self):
        return self.v


@pytest.fixture
def run():
    servers = []

    def start(source):
        srv = make_server(source, "127.0.0.1", 0)
        threading.Thread(target=srv.serve_forever, daemon=True).start()
        servers.append(srv)
        base = f"http://127.0.0.1:{srv.server_port}"

        def get(path):
            with urllib.request.urlopen(base + path, timeout=5) as r:
                return r.status, r.headers["Content-Type"], r.read()
        return get
    yield start
    for s in servers:
        s.shutdown()
        s.server_close()


def test_static_routes(run):
    get = run(Mutable())
    status, ctype, body = get("/")
    assert status == 200 and ctype.startswith("text/html") and b"<title>Teleprompter</title>" in body
    for path in ("/font.ttf", "/font-mono.ttf"):
        status, ctype, body = get(path)
        assert ctype == "font/ttf" and len(body) > 10_000
    for path in ("/font-dyslexic.woff2", "/font-dyslexic-bold.woff2"):
        status, ctype, body = get(path)
        assert ctype == "font/woff2" and body[:4] == b"wOF2"
    for path in HDR_PNGS:
        assert get(path)[2] == HDR_PNGS[path]
    with pytest.raises(urllib.error.HTTPError) as e:
        get("/nope")
    assert e.value.code == 404


def test_api_follows_content_without_version(run):
    src = Mutable()
    get = run(src)
    first = json.loads(get("/api/script")[2])
    assert first["title"] == "demo"
    assert first["rows"] == [{"text": "Hello there.", "heading": "Intro", "tag": "", "ref": 1}]
    assert json.loads(get("/api/script")[2])["version"] == first["version"]
    src.script = Script("demo", [Row("Changed.")])
    assert json.loads(get("/api/script")[2])["version"] != first["version"]


def test_api_uses_version_to_skip_loads(run):
    src = Versioned()
    get = run(src)
    a = json.loads(get("/api/script")[2])
    get("/api/script")
    assert src.loads == 1 and a["version"] == "1"
    src.v = "2"
    src.script = Script("demo", [Row("New.")])
    b = json.loads(get("/api/script")[2])
    assert src.loads == 2 and b["version"] == "2" and b["rows"][0]["text"] == "New."


def test_api_error_is_503(run):
    class Broken:
        def load(self):
            raise OSError("file is locked")
    with pytest.raises(urllib.error.HTTPError) as e:
        run(Broken())("/api/script")
    assert e.value.code == 503 and b"file is locked" in e.value.read()


def chunks(png):
    assert png[:8] == b"\x89PNG\r\n\x1a\n"
    i, out = 8, []
    while i < len(png):
        n, = struct.unpack(">I", png[i:i + 4])
        kind, data = png[i + 4:i + 8], png[i + 8:i + 8 + n]
        crc, = struct.unpack(">I", png[i + 8 + n:i + 12 + n])
        assert crc == zlib.crc32(kind + data)
        out.append((kind, data))
        i += 12 + n
    return out


def test_hdr_png_is_valid_pq_bt2020():
    c = chunks(hdr_png((1.0, 0.0, 0.0), size=2))
    assert [k for k, _ in c] == [b"IHDR", b"cICP", b"IDAT", b"IEND"]
    assert c[1][1] == bytes([9, 16, 0, 1])
    w, h, depth, ctype = struct.unpack(">IIBB", c[0][1][:10])
    assert (w, h, depth, ctype) == (2, 2, 16, 2)
    assert len(zlib.decompress(c[2][1])) == 2 * (1 + 2 * 6)


def test_pq_curve():
    assert pq(0) == pytest.approx(0, abs=1e-6)
    assert pq(10000) == pytest.approx(1)
    assert pq(203) == pytest.approx(0.58, abs=0.01)


def test_cli_errors(tmp_path, capsys):
    assert main([str(tmp_path / "missing.md")]) == 1
    assert "missing.md" in capsys.readouterr().err
    with pytest.raises(SystemExit):
        main([])
