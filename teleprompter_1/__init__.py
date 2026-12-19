"""A full-screen teleprompter in the browser, paced word by word, for any script source."""

from .server import make_server, serve
from .sources import CsvSource, FileSource, JsonSource, Row, Script, Source, TextSource, parse_text, source_for

__version__ = "0.3.0"
__all__ = ["CsvSource", "FileSource", "JsonSource", "Row", "Script", "Source", "TextSource", "make_server",
           "parse_text", "serve", "source_for", "__version__"]
