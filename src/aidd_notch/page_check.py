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
import itertools
import re

from aidd_notch.findings import Finding
from aidd_notch.model import unseen
from aidd_notch.pages import V, markdown
from aidd_notch.render import draw

# What a value's drawing may not hold, though it is one paragraph: each draws something other than the text a reader sees.
UNSHOWN = (
    (lambda shown: "<img " in shown, "value-image"),
    (lambda shown: ' title="' in shown, "value-link-title"),
    (lambda shown: re.search(r"<a [^>]*>\s*</a>", shown), "value-empty-link"),
    (lambda shown: not entities.unescape(re.sub(r"<[^>]*>", "", shown)).strip(), "value-no-text"),
)


def alone(value: V) -> tuple[str, tuple[str, dict] | None]:
    """A value drawn alone: what it shows, and why it cannot go into a page as it is, as a code and its parameters;
    none when it can."""
    html = draw(value.markdown())
    if value.code:
        return held(value.text, html)
    if "raw HTML omitted" in html:
        return "", ("value-raw-html", {})
    if "<del>" in html:
        return "", ("value-struck", {})
    if not (html.startswith("<p>") and html.endswith("</p>\n") and html.count("<p>") == 1 and html.count("</p>") == 1):
        return "", ("value-not-paragraph", {})
    shown = html[3:-5]
    return ("", why) if (why := unshown(shown)) else (shown, None)


def held(term: str, html: str) -> tuple[str, tuple[str, dict] | None]:
    """A value drawn as code must be one code span that holds the term as written, escaped as the renderer escapes text:
    a backtick in the term, or a space at its ends, makes the page show another text than the one the proof looks for."""
    code = "<code>" + term.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace('"', "&quot;") + "</code>"
    if html != f"<p>{code}</p>\n":
        return "", ("value-code-changed", {})
    return code, None


def unshown(shown: str) -> tuple[str, dict] | None:
    """Why what a value draws is not text a reader sees; none when it is."""
    if hidden := next((char for char in shown if unseen(char)), None):
        return "value-unseen", {"char": f"{ord(hidden):04X}"}
    return next(((code, {}) for test, code in UNSHOWN if test(shown)), None)


def source(value: V) -> dict:
    """The place of a page's finding: the value's own file and place."""
    return {"source": value.file, **value.place}


def check_page(path: str, parts: list) -> list[Finding]:
    values = [part for part in parts if isinstance(part, V)]
    drawn = [alone(value) for value in values]
    found = [Finding(why[0], path, source(value), why[1]) for value, (_, why) in zip(values, drawn) if why]
    if found:
        return found
    chunks = tokened(parts, len(values))
    page = draw(markdown(parts))
    if len(chunks) != 2 * len(values) + 1:
        return [Finding("value-count", path)]
    at = 0
    for k, chunk in enumerate(chunks):
        expected = chunk if k % 2 == 0 else drawn[int(chunk)][0]
        if not page.startswith(expected, at):
            return [differs(path, chunks, values, k)]
        at += len(expected)
    return [] if at == len(page) else [Finding("page-holds-more", path)]


def tokened(parts: list, count: int) -> list[str]:
    """The skeleton drawn with a token in each value's place, cut at the tokens: its text, then each value's number.
    The skeleton may already hold a token's form, from a datum it shows as it is (a proof's path) or a label's filling:
    then it is drawn again with a prefix of letters the first drawing does not hold, which a drawing keeps as plain."""
    skeleton = with_tokens(parts, "VALUE")
    chunks = re.split(r"VALUE(\d+)ZZ", skeleton)
    if len(chunks) == 2 * count + 1:
        return chunks
    prefix = next(prefix for prefix in (f"VALUE{'Q' * k}" for k in itertools.count(1)) if prefix not in skeleton)
    return re.split(prefix + r"(\d+)ZZ", with_tokens(parts, prefix))


def with_tokens(parts: list, prefix: str) -> str:
    numbered = iter(itertools.count())
    return draw("".join(part if isinstance(part, str) else f"{prefix}{next(numbered):04d}ZZ" for part in parts))


def differs(path: str, chunks: list[str], values: list[V], k: int) -> Finding:
    """Where the page first differs: the value of that piece, or the one before when the piece is the skeleton's (the
    first value when none comes before), and, as `other`, the neighbour on the other side of the piece: one of the two
    breaks the page, when one value at a time changes."""
    if not values:
        return Finding("page-differs", path)
    if k % 2:
        named, other = int(chunks[k]), int(chunks[k - 2]) if k > 1 else None
    else:
        named, other = int(chunks[max(k - 1, 1)]), int(chunks[k + 1]) if 0 < k < len(chunks) - 1 else None
    near = None if other is None else {"file": values[other].file, "place": values[other].place}
    return Finding("value-changes-around", path, source(values[named]), {"other": near})
