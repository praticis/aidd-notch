"""What the tests of the translations share: where each English page's translation lives, the mark and the note it
opens with, the link it must have where its English has one, its glossary, and what the pinned renderer draws of it."""
import hashlib
import html
import os
import re
import tomllib
import unicodedata
import urllib.parse
from collections import Counter
from itertools import zip_longest

from doors import DOCS, LANGS, OWN, ROOT, addresses, anchors, mine, prose, read, resolve

from aidd_notch import render

BAR = ('<p align="center">\n  <a href="README.md">English</a> ·\n'
       '  <a href="README.pt-BR.md">Português (Brasil)</a> ·\n  <a href="README.es.md">Español</a> ·\n'
       '  <a href="README.zh-CN.md">简体中文</a>\n</p>\n')
# A blank line ends an HTML block: the logo's, then the bar's.
OPENING = re.compile(r'\A(<p align="center">\n.*?\n</p>\n)\n(<p align="center">\n.*?\n</p>\n)\n', re.S)
HEAD = re.compile(r"<!-- translation of README\.md, git blob ([0-9a-f]{40}) -->\n\n((?:>[^\n]*\n)+)\n")
CENTERED = re.compile(r'^<p align="center">\n.*?\n</p>$', re.S | re.M)
PRE = re.compile(r"<pre\b.*?</pre>", re.S)
IMAGE = re.compile(r'<img\b[^>]*?\balt="([^"]*)"[^>]*>')
FILLERS = "\u115f\u1160\u3164\uffa0\u2800"


def opening(text):
    """A README's logo block and bar, and what follows them; none when it does not open with them."""
    found = OPENING.match(text)
    return found and (found[1], found[2], text[found.end():])


def head(text):
    """The head of a translation right after its bar: the mark and the quoted paragraph; none when it has none."""
    found = opening(text)
    return found and HEAD.match(found[2])


def headless(text):
    """A translation without its head: what it shares with the English."""
    found, top = opening(text), head(text)
    return f"{found[0]}\n{found[1]}\n{found[2][top.end():]}" if top else text


def blob(text):
    """The git blob id of a text as `read_text` gives it, in LF: under `/README*.md text eol=lf`, what git stores, even
    when an editor rewrote the file in CRLF."""
    data = text.encode()
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


def lone_return(data):
    """Whether bytes hold a carriage return with no line feed after it, which `read_text` reads as a line break and
    git keeps: the mark would name no blob."""
    return re.search(rb"\r(?!\n)", data) is not None


def spans(page):
    return Counter(re.findall(r"<code>(.*?)</code>", PRE.sub("", page), re.S))


def centered(text):
    return [re.sub(r'\balt="[^"]*"', 'alt=""', block) for block in CENTERED.findall(text)]


def shows_nothing(fragment):
    """Whether a piece of HTML shows a reader nothing, its tags taken out and its entities read: no letter, number,
    punctuation or symbol, only spaces, marks, and control, format or unassigned characters, such as a zero-width space
    or a variation selector, and the Hangul and Braille fillers, which are drawn blank."""
    words = html.unescape(re.sub(r"<[^>]*>", "", fragment))
    return all(unicodedata.category(char)[0] in "ZCM" or char in FILLERS for char in words)


def blank_alts(text, page):
    """Each `alt` that shows a reader nothing: in the HTML of the source, and in an image the pinned renderer draws."""
    return [alt for alt in re.findall(r'\balt="([^"]*)"', text + page) if shows_nothing(alt)]


def wordless(page):
    """The links of a drawn page that show a reader nothing, an image counting as its `alt`, which a screen reader reads
    as the link's name."""
    return [target for target, words in re.findall(r'<a href="([^"]*)"[^>]*>(.*?)</a>', page, re.S)
            if shows_nothing(IMAGE.sub(r"\1", words))]


def brackets(text):
    """The brackets a reader sees, which a link by reference with no definition shows as its source."""
    return Counter(re.findall(r"[\[\]]", visible(text)))


def visible(text):
    """The words a reader sees of what the pinned renderer draws, code taken out."""
    page = re.sub(r"<pre\b.*?</pre>|<code>.*?</code>|<!--.*?-->", " ", render.draw(text), flags=re.S)
    return html.unescape(re.sub(r"<[^>]*>", "", page))


def stray(text):
    """What a reader would see of the Markdown itself: a `**`, a `](` or `]（`, the `][` of a link by reference with no
    definition, the `[^` of a footnote with no text, or a lone `*` or `_`."""
    return re.findall(r"\]\(|\]（|\]\[|\[\^|[*_]+", visible(text))


def readmes(names):
    """The translations among some names, in any case: a `readme.fr.md` is one the bar would have to name."""
    return sorted(name for name in names if re.fullmatch(r"readme\..+\.md", name, re.I))


GUIDES = ["CONTRIBUTING.md", "SECURITY.md"]
# Each English page that has a translation in each language of the bar.
SOURCES = ["README.md", *GUIDES, *DOCS]
SCHEME = re.compile(r"[a-z][a-z0-9+.-]*:")
MARK = re.compile(r"\A<!-- translation of ([\w./-]+), git blob ([0-9a-f]{40}) -->\n\n")
# What each glossary fixes: the language's name in the bar, the index's heading, the link back to it, the mark of a
# page only in English, and the note each translation opens with.
FIXED = {"language", "contents", "back", "only_in_english", "note"}


def counterpart(path, lang):
    """Where an English page's translation into a language lives, or None for a page that has none."""
    if path == "README.md":
        return f"README.{lang}.md"
    return f"docs/{lang}/{path.removeprefix('docs/')}" if path in GUIDES or path in DOCS else None


def pairs(sources=SOURCES, langs=LANGS):
    """Each English page with its translation and the translation's language."""
    return [(source, counterpart(source, lang), lang) for source in sources for lang in langs]


def translated(path):
    """Whether a page of the tree is an English page with translations, or one of them."""
    return path in SOURCES or path in {translation for _, translation, _ in pairs()}


def mark(text, source):
    """The blob a translation names of its English, or None: the README's right after its bar, another's on its first
    line, naming that page."""
    if source == "README.md":
        top = head(text)
        return top and top[1]
    top = MARK.match(text)
    return top and top[1] == source and top[2]


def unmarked(text):
    """A translated page without its mark, on its first line, and its note, its first quote: what it shares with its
    English."""
    return re.sub(r"^(?:>[^\n]*\n)+\n", "", MARK.sub("", text, count=1), count=1, flags=re.M)


def body(text, source):
    return headless(text) if source == "README.md" else unmarked(text)


def relative(path, start):
    """A path of the tree as a link from a page written at `start` reads it."""
    return os.path.relpath(ROOT / path, (ROOT / start).parent).replace(os.sep, "/")


def decoded(target):
    """An address as a browser reads it: entities and percent-encoding taken back to characters."""
    return urllib.parse.unquote(html.unescape(target))


def destination(source, path):
    """The page of the tree a link of `source` leads to, or None when it leads out of it."""
    file = mine(path) if path.startswith(OWN) else resolve(source, path)
    return file.relative_to(ROOT).as_posix() if file and file.is_relative_to(ROOT) else None


def moved(english, translation, anchor, page):
    """The anchor of the translation's heading in the place of the English heading that `anchor` names."""
    old, new = anchors(page(english)), anchors(page(translation))
    return new[old.index(anchor)] if anchor in old and old.index(anchor) < len(new) else anchor


def written(path, source, translation, other):
    """The path a translation writes where its English writes `path` to a page whose translation, or itself, is `other`:
    the English's own where nothing moves, and otherwise from where the translation is, the `./` and the trailing `/`
    kept; a full link moves only to another page."""
    if path.startswith(OWN):
        return path if other == destination(source, path) else re.sub(r"(?<=/main/)[^?#]+", other, path)
    if other == destination(source, path) and (ROOT / source).parent == (ROOT / translation).parent:
        return path
    new = relative(other, translation)
    new = f"./{new}" if path.startswith("./") and not new.startswith("../") else new
    return f"{new}/" if path.endswith("/") else new


def mapped(source, translation, lang, target, page=read):
    """The target a translation's link must have where its English, `source`, has `target`: the same page, or that
    page's translation in the language, and the anchor of the heading in the same place."""
    path, sign, anchor = target.partition("#")
    english = destination(source, path) if path else source
    if not english or SCHEME.match(target) and not target.startswith(OWN):
        return target
    other = counterpart(english, lang) or english
    if anchor and other != english and english.endswith(".md"):
        anchor = moved(english, other, anchor, page)
    return (written(path, source, translation, other) if path else "") + sign + anchor


def drawn(text):
    """The addresses of a page's links and images, in order, as the pinned renderer draws them and a browser reads
    them."""
    return [decoded(target) for target in re.findall(r'<(?:a href|img src)="([^"]*)"', render.draw(text))]


def written_html(text):
    """The addresses of the HTML a page writes outside its centered blocks, which the pinned renderer omits, read as
    the front door reads them."""
    return addresses(prose(CENTERED.sub("", text)))


def misrouted(source, translation, lang, text, english, page=read):
    """Each link of a translation, its mark and note taken out, that is not the one the English's link in its place
    must have there."""
    def route(found):
        return [mapped(source, translation, lang, target, page) for target in found]
    shown = zip_longest(drawn(text), route(drawn(english)))
    hidden = zip_longest(written_html(text), route(written_html(english)))
    return [f"{translation}: {got} where {want}" for got, want in (*shown, *hidden) if got != want]


def glossary(lang):
    return tomllib.loads(read(f"docs/{lang}/glossary.toml"))


def note_faults(source, translation, text, words):
    """What a translation's quote in the place of the note is when it is not its glossary's note, one line with a link
    to the English: the README's right after its mark, past the bar, and another page's right after its mark and its
    title, and on a page of `docs/` after the link back to the index too."""
    fixed = words["fixed"]
    want = "> " + fixed["note"].format(english=relative(source, translation)) + "\n"
    if source == "README.md":
        top, where = head(text), "its mark"
        quote = top and top[2]
    else:
        back = rf"\[{re.escape(fixed['back'])}\]\([^)\s]+\)\n\n" if source in DOCS else ""
        where = "its link back" if back else "its title"
        top = re.match(MARK.pattern + r"# [^\n]+\n\n" + back + r"((?:>[^\n]*\n)+)", text)
        quote = top and top[3]
    return [] if quote == want else [f"{translation}: no note {want.strip()} right after {where}"]


def english_only(translation, target):
    """Whether a link of a translation leads to a page of the tree that has no translation and is none."""
    file = resolve(translation, target)
    if file is None or not file.is_relative_to(ROOT) or not file.is_file():
        return False
    return not translated(file.relative_to(ROOT).as_posix())


def unmarked_links(translation, text, marker):
    """The links of a translation to a page only in English with no mark of its language right after them, and the
    marks after any other link."""
    faults = []
    for target, after in re.findall(r'<a href="([^"]*)"[^>]*>.*?</a>([^<]*)', render.draw(text), re.S):
        need, has = english_only(translation, decoded(target)), bool(re.match(r"\s?" + re.escape(marker), after))
        if need != has:
            faults.append(f"{translation}: {decoded(target)}: {'no' if need else 'a'} mark {marker}")
    return faults


def folded(text):
    return unicodedata.normalize("NFC", text).casefold()


def glossary_faults(glossaries):
    """What the glossaries, by language, do not agree on or lack, and each word to avoid that is part of a word to
    use."""
    faults, terms = [], set()
    for lang, words in glossaries.items():
        faults += [f"{lang}: no {key} in [fixed]" for key in sorted(FIXED - set(words.get("fixed", {})))]
        entries = words.get("term", [])
        terms.add(tuple(sorted(term["en"] for term in entries)))
        uses = [folded(term["use"]) for term in entries]
        faults += [f"{lang}: {avoid} is part of a word to use" for term in entries for avoid in term.get("avoid", [])
                   if any(folded(avoid) in use for use in uses)]
    return faults + (["the glossaries do not give the same terms"] if len(terms) > 1 else [])


def avoided(lang, text, words):
    """Each word to avoid that a translation's reader sees: as a whole word, but in Chinese, which has no spaces."""
    seen = folded(visible(text))
    return [avoid for term in words.get("term", []) for avoid in term.get("avoid", []) if re.search(
        re.escape(folded(avoid)) if lang.startswith("zh") else rf"\b{re.escape(folded(avoid))}\b", seen)]
