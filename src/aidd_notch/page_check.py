"""Each generated page, drawn by GitHub's renderer, must be the generator's skeleton with each value in its place, and
nothing else.

A value is drawn alone: it must be one paragraph of text, with no raw HTML and no struck text, and what it draws must
show text and only text: no image, no link's title, no link with no text, and no control or invisible character, even
one written as a reference such as `&#8203;`. The page is drawn twice:
as it is, and with a plain token in place of each value. The page as it is must then be, byte for byte, the page of
tokens with each value's own drawing put where its token is. A value that changes what stands around it, that the
renderer hides, or that it draws as a list, a heading, a table or a block of code, breaks that equality and is said."""
from __future__ import annotations

import html as entities
import re

from aidd_notch.model import unseen
from aidd_notch.pages import V, markdown
from aidd_notch.render import draw

TOKEN = re.compile(r"VALUE(\d{4})ZZ")
# What a value's drawing may not hold, though it is one paragraph: each draws something other than the text a reader sees.
UNSHOWN = (
    (lambda shown: "<img " in shown, "holds an image, which the page shows in place of text"),
    (lambda shown: ' title="' in shown, "holds a link's title, which the page shows only under the pointer"),
    (lambda shown: re.search(r"<a [^>]*>\s*</a>", shown), "holds a link with no text to read"),
    (lambda shown: not entities.unescape(re.sub(r"<[^>]*>", "", shown)).strip(), "shows no text"),
)


def alone(value: V) -> tuple[str, str | None]:
    """A value drawn alone: what it shows, and why it cannot go into a page as it is; none when it can."""
    html = draw(value.markdown())
    if value.code:
        return held(value.text, html)
    if "raw HTML omitted" in html:
        return "", "holds raw HTML or a comment, which the page hides"
    if "<del>" in html:
        return "", "holds struck text, which the page shows as no longer holding"
    if not (html.startswith("<p>") and html.endswith("</p>\n") and html.count("<p>") == 1 and html.count("</p>") == 1):
        return "", ("is not one paragraph of text: the page would draw it as something else (a list, a heading, a table, a "
                    "block of code) or hide it")
    shown = html[3:-5]
    return ("", why) if (why := unshown(shown)) else (shown, None)


def held(term: str, html: str) -> tuple[str, str | None]:
    """A value drawn as code must be one code span that holds the term as written, escaped as the renderer escapes text:
    a backtick in the term, or a space at its ends, makes the page show another text than the one the proof looks for."""
    code = "<code>" + term.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;") + "</code>"
    if html != f"<p>{code}</p>\n":
        return "", "is not drawn as code that holds the term as written: a backtick, or a space at its ends, changes it"
    return code, None


def unshown(shown: str) -> str | None:
    """Why what a value draws is not text a reader sees; none when it is."""
    if hidden := next((char for char in shown if unseen(char)), None):
        return f"draws a control or invisible character (U+{ord(hidden):04X})"
    return next((why for test, why in UNSHOWN if test(shown)), None)


def check_page(path: str, parts: list) -> list[str]:
    values = [part for part in parts if isinstance(part, V)]
    drawn = [alone(value) for value in values]
    found = [f"{path}: {value.where}: {why}" for value, (_, why) in zip(values, drawn) if why]
    if found:
        return found
    numbered = iter(range(len(values)))
    skeleton = draw("".join(part if isinstance(part, str) else f"VALUE{next(numbered):04d}ZZ" for part in parts))
    page = draw(markdown(parts))
    chunks = TOKEN.split(skeleton)
    if len(chunks) != 2 * len(values) + 1:
        return [f"{path}: the page's skeleton does not show each value once"]
    at = 0
    for k, chunk in enumerate(chunks):
        expected = chunk if k % 2 == 0 else drawn[int(chunk)][0]
        if not page.startswith(expected, at):
            near = values[int(chunks[k if k % 2 else max(k - 1, 1)])] if values else None
            where = near.where if near else "the generator's text"
            return [f"{path}: {where}: on the page the value does not appear as written: it changes what stands around it"]
        at += len(expected)
    return [] if at == len(page) else [f"{path}: the page holds more than the skeleton and the values"]
