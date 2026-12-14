"""What a page of the front door points at: the tree, a page's anchors and links, where a link leads, and what the
index of a README links of `docs/`."""
import html
import os
import re
import threading
import urllib.parse
from collections import Counter
from pathlib import Path
from unittest import mock

from aidd_notch import render

ROOT = Path(__file__).resolve().parents[1]
OWN = "https://github.com/praticis/aidd-notch/"
# HTML's spaces, the only ones that part a tag's name, attributes and values for a browser: another that Python's `\s`
# holds, such as a no-break space or a vertical tab, is part of a name or a value.
SPACE = r" \t\n\f\r"
# An attribute of an HTML tag as a browser reads it: a name, and maybe `=` and a value in double quotes, single quotes
# or none; and a tag, whose name CommonMark allows, up to the `>` outside a quoted value. A drawn page escapes its words
# and its code, which are in no tag, though they may hold `src=`; a quoted value is no attribute, though it may too.
ATTRIBUTE = re.compile(rf"""(=?[^{SPACE}/<>=]++)(?:[{SPACE}]*+(=)[{SPACE}]*+("[^"]*+"|'[^']*+'|[^{SPACE}<>]*+))?+""")
TAG = re.compile(rf"<[a-z][a-z0-9-]*+(?=[{SPACE}/>])((?:[{SPACE}/]++|{ATTRIBUTE.pattern})*+)>", re.I)
# The start of a tag with more than its name. A browser may read one where TAG reads none: with a `<` or a lone `=`
# where an attribute goes, with no `>`, or after a quote left open; its links would be checked nowhere.
START = re.compile(rf"<[a-z][a-z0-9-]*+(?=[{SPACE}/])", re.I)
# An address in a form CommonMark keeps: in double quotes, single quotes or none; another is not read.
VALUE = re.compile(rf""""([^"]*)"|'([^']*)'|([^{SPACE}"'=<>`]+)""")
# The spaces that end a bare link for the pinned renderer: another, such as a no-break space, is part of it.
BREAK = r" \t\n\r"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


# The languages of the English README's bar: each has its README beside it and its folder of `docs/`.
LANGS = re.findall(r'href="README\.([\w-]+)\.md"', read("README.md"))
# The reference, a page per section, at the first level of `docs/`, whose only folders are the languages': read at any
# depth all the same, so that a page in another folder is still a door.
DOCS = sorted(page.relative_to(ROOT).as_posix() for page in (ROOT / "docs").rglob("*.md")
              if page.relative_to(ROOT / "docs").parts[0] not in LANGS)


def translations_in(root=ROOT):
    """Each page in a language's folder of `docs/`, at any depth: one deeper than its English is still a door, and
    one with no English page."""
    return sorted(page.relative_to(root).as_posix() for lang in LANGS for page in (root / "docs" / lang).rglob("*.md"))


def whole(text):
    """A page as the pinned renderer draws it with its HTML kept: what is code, an HTML block or a definition is the
    renderer's to say, by the tool's own draw, with the tool's options and the one more that keeps the HTML. A link or
    an image of Markdown, inline, by a definition or bare, is drawn as a tag; code is drawn escaped, so that a link
    shown as an example is no tag; and the HTML stays as written, for its tags to be read. That GitHub draws the same
    page, and what its sanitizer keeps of it, is best effort."""
    # The wheel's own call keeps each page's tree; the tool's draw frees it. Its options are swapped for this draw
    # alone, and a draw in another thread meanwhile would keep the HTML too, or leave it kept after.
    if threading.active_count() > 1:
        raise RuntimeError("the page read swaps the renderer's options: no other thread may draw meanwhile")
    with mock.patch.object(render, "options", render.options | render.cmark.Options.CMARK_OPT_UNSAFE):
        return render.draw(text)


def worded(page):
    """The words of a drawn page read as HTML, its tags and its code taken out: a tag the pinned renderer draws as
    words, such as `<a href="a.md"title="a">` in a sentence, which GitHub may keep for a browser to read."""
    return html.unescape(TAG.sub(" ", re.sub(r"<code[^>]*>[^<]*</code>", " ", page)))


def anchors(text):
    """The anchors of a page's headings, in order, each of a heading the pinned renderer draws from Markdown, so that
    one in code or in HTML is none, by GitHub's rule as best known: its words in lower case, no punctuation but `-`
    and `_`, spaces as `-`, and a number after a repeat."""
    found, seen = [], {}
    for heading in re.findall(r"<h[1-6]>(.*?)</h[1-6]>", render.draw(text), re.S):
        slug = re.sub(r"[^\w\- ]", "", html.unescape(re.sub(r"<[^>]*>", "", heading)).lower()).replace(" ", "-")
        found.append(slug if slug not in seen else f"{slug}-{seen[slug]}")
        seen[slug] = seen.get(slug, 0) + 1
    return found


def slugs(text):
    return set(anchors(text))


def followed(text, page=None):
    """Each address a page gives a browser, in order and as a browser reads it: of a link or an image the pinned
    renderer draws from Markdown and of an `href`, `src` or `srcset` of the HTML it keeps, then of a tag it draws as
    words. A `srcset` is read as one address, so that one of two candidates leads nowhere. A footnote's own links, the
    only ones the renderer gives an `id` or a `class`, are none."""
    page = whole(text) if page is None else page
    own = Counter(re.findall(r'<a href="([^"]*)" (?:id|class)=', render.draw(text)))
    found = []
    for address in addresses(page) + addresses(worded(page)):
        if own[address]:
            own[address] -= 1
        else:
            found.append(urllib.parse.unquote(html.unescape(address)))
    return found


def targets(text, page=None):
    """Each target of a page: each address it gives a browser, and each bare link of this repository among its words
    that is no link, as in an HTML block."""
    page = whole(text) if page is None else page
    found = followed(text, page)
    bare = re.findall(rf"(?<![(\"]){re.escape(OWN)}[^{BREAK})\"'<>]+", worded(page))
    return found + list((Counter(bare) - Counter(found)).elements())


def listed(text):
    """Each address a form in YAML writes, wherever it writes it, in code too: a form is no page, and its Markdown is
    indented as a page's code is. A Markdown link's, a definition's, an HTML attribute's, and each link of this
    repository."""
    return (re.findall(rf"\]\(([^){BREAK}]+)", text)
            + re.findall(rf"^[ \t]*+\[(?!\^)[^\]\n]+\]:[ \t]*+(?:\n[ \t]*+)?+<?([^{BREAK}>]+)", text, re.M)
            + addresses(text) + re.findall(rf"{re.escape(OWN)}[^{BREAK})\"'>]+", text))


def addressed(name, text):
    """The targets of a file, or of a text read as that file, and what of its HTML is in a form not read: a page's as
    the pinned renderer draws it, and a form's in YAML as written."""
    if not name.endswith(".md"):
        return listed(text), unread(text)
    page = whole(text)
    return targets(text, page), unread(page)


def attributes(body):
    """Each `href`, `src` or `srcset` with `=` in a tag of a drawn page, in order, with its address, or None when it is
    in a form not read."""
    found = []
    for tag in TAG.finditer(body):
        for name, sign, written in ATTRIBUTE.findall(tag[1]):
            if sign and name.lower() in ("href", "src", "srcset"):
                value = VALUE.fullmatch(written)
                found.append((name, value and "".join(value.groups(""))))
    return found


def addresses(body):
    """The addresses the tags of a drawn page give, in order."""
    return [address for _, address in attributes(body) if address is not None]


def unread(body):
    """What of the HTML of a drawn page is in a form not read: an address, such as `href=` with none, in a tag it keeps
    or draws as words, and a tag it keeps."""
    tags = {tag.start() for tag in TAG.finditer(body)}
    return ([f'{name}= in a form not read: write it {name.lower()}="…"'
             for name, address in attributes(body) + attributes(worded(body)) if address is None]
            + [f'{start[0]}: a tag not read: write its attributes name="…" and end it with >'
               for start in START.finditer(body) if start.start() not in tags])


def mine(target):
    """The file of this repository that an absolute link of it names, or None when it names none."""
    named = re.match(re.escape(OWN) + r"(?:actions/workflows/([^/?#]+)|(?:blob|tree)/main/([^?#]+))", target)
    return named and ROOT / (f".github/workflows/{named[1]}" if named[1] else named[2])


def resolve(name, target):
    """The file a link names, or None when it leaves the repository."""
    if re.match(r"[a-z][a-z0-9+.-]*:", target):
        return mine(target)
    path = target.partition("#")[0]
    # GitHub resolves a relative link by its text, as a URL: `docs/../README.md` is the README, with or without `docs/`.
    return Path(os.path.normpath((ROOT / name).parent / path)) if path else ROOT / name


def broken(name, relative=True, text=None):
    """What the links of a file, or of a text read as that file, point at and do not find: a file, or a heading in a
    page; and an HTML address or tag in a form not read, which would be checked nowhere."""
    given, faults = addressed(name, read(name) if text is None else text)
    lost = [f"{name}: {fault}" for fault in faults]
    for target in sorted(set(given)):
        if not relative and not target.startswith(OWN):
            lost.append(f"{name}: {target}: not a link of this repository by its full address")
            continue
        # The tree checked here is the one `main` gets: a file on another branch may differ, or be gone.
        if re.match(re.escape(OWN) + r"(?:blob|tree)/(?!main/)", target):
            lost.append(f"{name}: {target}: not on main")
            continue
        file = resolve(name, target)
        if file is None:
            continue
        if not file.exists():
            lost.append(f"{name}: {target}: no such file")
        elif "#" in target and file.suffix == ".md" and target.partition("#")[2] not in slugs(
                file.read_text(encoding="utf-8")):
            lost.append(f"{name}: {target}: no such heading")
    return lost


def found(pattern, text, what):
    match = re.search(pattern, text, re.S)
    assert match, what
    return match[0] if match.lastindex is None else match[1]


def index(text, pages, heading="Contents"):
    """What the index of a README, the section under its heading as the pinned renderer draws it, misses of the pages
    of `docs/`: a page it does not link by words a reader sees, or links more than once; a zero-width space still
    counts as a word. A link of another section only has to lead somewhere."""
    section = found(rf"<h2>{re.escape(heading)}</h2>\n(.*?)(?=<h[1-6]>|\Z)", render.draw(text),
                    f"the README has no `## {heading}`")
    links = re.findall(r'<a href="([^"]*)"[^>]*>(.*?)</a>', section, re.S)
    files = (resolve("README.md", target) for target, words in links if re.sub(r"<[^>]*>", "", words).strip())
    linked = [file.relative_to(ROOT).as_posix() for file in files
              if file is not None and file.is_relative_to(ROOT / "docs")]
    return ([f"{page}: not in the index" for page in pages if page not in linked]
            + [f"{page}: linked {linked.count(page)} times" for page in pages if linked.count(page) > 1])
