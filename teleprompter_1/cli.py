"""teleprompter-1: a full-screen teleprompter in the browser, for any script source.

  teleprompter-1 script.md                       # Markdown / text: headings and --- split the rows
  teleprompter-1 script.json                     # or .csv with a 'text' column
  teleprompter-1 --source my_source.py:Notes notes.xlsx    # your own source; the arguments go to Notes(...)

Open the printed address on any device on the network (a tablet under the camera, say). The page follows the file:
save it and the open page updates and keeps its place.
"""

from __future__ import annotations

import argparse
import sys

from . import __version__
from .server import serve
from .sources import load_plugin, source_for


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="teleprompter-1", description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("args", nargs="*", metavar="ARG",
                    help="the script file; with --source, the arguments for your source")
    ap.add_argument("--source", metavar="MODULE:NAME",
                    help="custom source: module:name or path/to/file.py:name, called with the ARGs")
    ap.add_argument("--port", type=int, default=8766, help="default 8766")
    ap.add_argument("--host", default="0.0.0.0",
                    help="0.0.0.0 = the whole local network, no password (default); 127.0.0.1 = this computer only")
    ap.add_argument("--version", action="version", version=f"teleprompter-1 {__version__}")
    a = ap.parse_args(argv)
    try:
        if a.source:
            source = load_plugin(a.source, a.args)
        elif len(a.args) == 1:
            source = source_for(a.args[0])
        else:
            ap.error("give one script file, or --source MODULE:NAME with its arguments")
        source.load()  # fail early, with the source's own message
    except (OSError, ValueError, ImportError) as e:
        print(f"teleprompter-1: {e}", file=sys.stderr)
        return 1
    try:
        serve(source, a.host, a.port)
    except OSError as e:
        print(f"teleprompter-1: cannot listen on {a.host}:{a.port}: {e}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
