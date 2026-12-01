"""GitHub's renderer: cmark-gfm, through the cmarkgfm package, with what GitHub adds to Markdown (tables, task boxes,
struck text, autolinks). The only module that imports it."""
from __future__ import annotations

try:
    from cmarkgfm import cmark
except ImportError:
    cmark = None
EXTENSIONS = ("table", "autolink", "tagfilter", "strikethrough", "tasklist")


def unready() -> str | None:
    """Why a page cannot be drawn here; none when it can."""
    return None if cmark else "the pages are checked with the `cmarkgfm` package, which is not installed here"


def draw(text: str) -> str:
    """The HTML the renderer writes for a text."""
    return cmark.markdown_to_html_with_extensions(text, extensions=EXTENSIONS)
