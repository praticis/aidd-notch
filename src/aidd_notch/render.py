"""GitHub's renderer: cmark-gfm, through the cmarkgfm package, with what GitHub adds to Markdown (tables, task boxes,
struck text, autolinks, footnotes). The only module that imports it."""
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
    """The HTML the renderer writes for a text. Footnotes are on, as on GitHub, where a footnote's definition leaves its
    place in the text: drawn without them, a value that GitHub hides would show."""
    return cmark.markdown_to_html_with_extensions(text, options=cmark.Options.CMARK_OPT_FOOTNOTES, extensions=EXTENSIONS)
