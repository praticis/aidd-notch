"""The README's translations: each names, by its git blob, the English it follows, and holds the English's code, link
targets, drawn tags and centered blocks; each README opens with the logo and the bar of the four languages; and what
the pinned renderer draws of each shows no stray mark, nor, in Chinese, a line broken between two wide characters."""
import hashlib
import html
import re
import unicodedata
from collections import Counter

import pytest
from test_front_door import DOORS, ROOT, read, targets

from aidd_notch import render

TRANSLATIONS = ["README.pt-BR.md", "README.es.md", "README.zh-CN.md"]
READMES = ["README.md", *TRANSLATIONS]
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


def drift(name, text, english):
    """Why a translation does not follow the English it names, and how to see what changed."""
    top = head(text)
    if not top:
        return [f"{name}: no mark of the English it follows right after the bar"]
    old, new = top[1], blob(english)
    return [] if old == new else [
        f"{name} follows README.md at {old}, and README.md is now {new}: commit README.md (in a shallow clone, run "
        f"`git fetch --unshallow`), see what changed with `git diff {old} {new}`, carry it into {name} and mark it "
        f"{new}, with a review by an agent expert in its language unless only the bar changed, or ask the author to"]


def lone_return(data):
    """Whether bytes hold a carriage return with no line feed after it, which `read_text` reads as a line break and
    git keeps: the mark would name no blob."""
    return re.search(rb"\r(?!\n)", data) is not None


def spans(page):
    return Counter(re.findall(r"<code>(.*?)</code>", PRE.sub("", page), re.S))


def tags(page):
    """Each tag of a drawn page in order, with its attributes, and each piece of HTML that the pinned renderer omits and
    GitHub shows, `<!-- raw HTML omitted -->`: an `alt` or a `title` is a reader's words, so only its value is free; a
    code block counts as one tag, and a code span as none, since `spans` counts them."""
    found = re.findall(r"<(?!/?code\b)[^>]*>", PRE.sub("<pre>", page))
    return [re.sub(r'\b(alt|title)="[^"]*"', r'\1=""', tag) for tag in found]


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


def held(text, english):
    """What a translation, its head taken out, does not hold of the English: its link targets are counted, not ordered,
    since a link written by reference is found after the inline ones, and the drawn tags hold their order."""
    mine = headless(text)
    page, model = render.draw(mine), render.draw(english)
    wrong = {"code blocks": PRE.findall(page) != PRE.findall(model), "code spans": spans(page) != spans(model),
             "link targets": Counter(targets(mine)) != Counter(targets(english)),
             "drawn tags": tags(page) != tags(model),
             "centered blocks": centered(mine) != centered(english),
             "visible brackets": brackets(mine) != brackets(english),
             "an empty alt": bool(blank_alts(mine, page)), "a link with no words": bool(wordless(page))}
    return [what for what, found in wrong.items() if found]


def head_faults(name, text):
    """What the head of a translation holds beyond the mark and one quoted paragraph whose only link is the English."""
    top = head(text)
    if not top:
        return [f"{name}: no mark and quote right after the bar"]
    drawn = render.draw(top[2])
    one = re.fullmatch(r"<blockquote>\n<p>(?:(?!</?p>).)*</p>\n</blockquote>\n", drawn, re.S)
    only = re.findall(r'<a href="([^"]*)"', drawn) == ["README.md"] and not re.search(r"<img|raw HTML omitted", drawn)
    return [] if one and only else [f"{name}: the head is more than one quoted paragraph whose only link is README.md"]


def visible(text):
    """The words a reader sees of what the pinned renderer draws, code taken out."""
    page = re.sub(r"<pre\b.*?</pre>|<code>.*?</code>|<!--.*?-->", " ", render.draw(text), flags=re.S)
    return html.unescape(re.sub(r"<[^>]*>", "", page))


def stray(text):
    """What a reader would see of the Markdown itself: a `**`, a `](` or `]（`, the `][` of a link by reference with no
    definition, the `[^` of a footnote with no text, or a lone `*` or `_`."""
    return re.findall(r"\]\(|\]（|\]\[|\[\^|[*_]+", visible(text))


def broad(char):
    return unicodedata.east_asian_width(char) in ("W", "F")


def bridge(char):
    """An ambiguous mark that is no letter (`“`, `…`, `×`, `①`, `Ⅰ`), which takes the width of the text around it."""
    return unicodedata.east_asian_width(char) == "A" and unicodedata.category(char)[0] != "L"


def reaches(run):
    """Whether a run, read away from a break, crosses only ambiguous marks before a wide character."""
    return next((broad(char) for char in run if not bridge(char)), False)


def wide(before, after):
    """Whether a line break between two lines shows as a space where none belongs: each neighbor wide or an ambiguous
    mark, and a wide character reached through those marks on one side; an ambiguous letter, accented or Greek, keeps
    its space, and so do marks between Latin words, as after `2×` or `Wait…`."""
    near = before[-1:] + after[:1]
    return len(near) == 2 and all(broad(char) or bridge(char) for char in near) and (
        reaches(reversed(before)) or reaches(after))


def wide_breaks(text):
    """Each line break a reader would see as a space where none belongs, with the two characters around it: inline tags
    taken out, each block's border kept apart, and code as a letter."""
    page = PRE.sub("\x1f", render.draw(text))
    page = re.sub(r"<code>.*?</code>", "x", page, flags=re.S)
    border = r"</?(?:p|li|ul|ol|h[1-6]|blockquote|table|thead|tbody|tr|th|td|hr|br)\b[^>]*>|<!--.*?-->"
    page = html.unescape(re.sub(r"<[^>]*>", "", re.sub(border, "\x1f", page, flags=re.S)))
    return [f"{before[-1:]}\\n{after[:1]}" for before, after in re.findall(r"(.*)\n(?=(.*))", page)
            if wide(before, after)]


def readmes(names):
    """The translations among some names, in any case: a `readme.fr.md` is one the bar would have to name."""
    return sorted(name for name in names if re.fullmatch(r"readme\..+\.md", name, re.I))


LOGO = '<p align="center">\n  <img src=".github/assets/logo/signature-light.svg" alt="A logo" height="100">\n</p>\n'
SHOWN = "```console\n$ aidd-notch status\nDone: B1\n```\n\n"
ENGLISH = (f"{LOGO}\n{BAR}\n**Status: early.** It keeps a plan as data, in [`pages/`](pages/STANDING.md).\n\n"
           f"## Quick start\n\n1. One item.\n2. Another, with `check`.\n\n{SHOWN}| A | B |\n|---|---|\n"
           "| one | [two](docs/example.md) |\n")
TRANSLATED = (f"{LOGO.replace('A logo', 'Um logo')}\n{BAR}\n"
              f"<!-- translation of README.md, git blob {blob(ENGLISH)} -->\n\n"
              "> Tradução do [README em inglês](README.md), que vale onde divergirem.\n\n"
              "**Estado: inicial.** Ele guarda um plano como dados, em [`pages/`](pages/STANDING.md).\n\n"
              f"## Início rápido\n\n1. Um item.\n2. Outro, com `check`.\n\n{SHOWN}| A | B |\n|---|---|\n"
              "| um | [dois](docs/example.md) |\n")


@pytest.mark.parametrize("name", TRANSLATIONS)
def test_a_translation_follows_the_english_it_names(name):
    assert drift(name, read(name), read("README.md")) == []


def test_a_new_english_is_found_with_what_to_run(tmp_path):
    assert drift("README.pt-BR.md", TRANSLATED, ENGLISH) == []
    old, new = blob(ENGLISH), blob(ENGLISH + "A new line.\n")
    [message] = drift("README.pt-BR.md", TRANSLATED, ENGLISH + "A new line.\n")
    assert old in message and f"`git diff {old} {new}`" in message and "`git fetch --unshallow`" in message
    assert message.endswith(f"mark it {new}, with a review by an agent expert in its language unless only the bar "
                            "changed, or ask the author to")
    # An editor that writes CRLF changes no word, and `read_text` reads it as git stores it.
    (tmp_path / "README.md").write_bytes(ENGLISH.replace("\n", "\r\n").encode())
    assert drift("README.pt-BR.md", TRANSLATED, (tmp_path / "README.md").read_text(encoding="utf-8")) == []


def test_the_english_has_no_lone_carriage_return():
    assert not lone_return((ROOT / "README.md").read_bytes())
    assert lone_return(b"a\rb") and not lone_return(b"a\r\nb")


@pytest.mark.parametrize("name", TRANSLATIONS)
def test_a_translation_holds_the_englishs_code_links_and_blocks(name):
    assert held(read(name), read("README.md")) == []


@pytest.mark.parametrize("old, new, what", [
    ("2. Outro, com `check`.\n", "", "drawn tags"), ("Done: B1", "Done: B2", "code blocks"),
    ("com `check`", "com `verificar`", "code spans"), ("(pages/STANDING.md)", "(pages/ROADMAP.md)", "link targets"),
    ("(pages/STANDING.md)", "(./pages/STANDING.md)", "link targets"),
    ("## Início rápido", "### Início rápido", "drawn tags"),
    ("signature-light.svg", "signature-dark.svg", "centered blocks"),
    ("**Estado: inicial.**", "Estado: inicial.", "drawn tags"), ('alt="Um logo"', 'alt=""', "an empty alt"),
    ('alt="Um logo"', 'alt="&nbsp;"', "an empty alt"), ('alt="Um logo"', 'alt="&#32;"', "an empty alt"),
    ('alt="Um logo"', 'alt="&#8203;"', "an empty alt"),
    ("dados, em", "dados, <sub>em</sub>", "drawn tags"),
    ("## Início", "<div>\nNota **solta**\n</div>\n\n## Início", "drawn tags"),
    ("guarda um plano", "guarda\\\num plano", "drawn tags"),
    ("## Início rápido\n\n", "## Início rápido\n\n---\n\n", "drawn tags"),
    ("[`pages/`](pages/STANDING.md)", "`pages/`[](pages/STANDING.md)", "a link with no words"),
    ("[`pages/`](pages/STANDING.md)", "`pages/`[&nbsp;](pages/STANDING.md)", "a link with no words"),
    ("[`pages/`](pages/STANDING.md)", "`pages/`[&#8288;](pages/STANDING.md)", "a link with no words"),
    ("dados, em", "dados, https://example.com em", "drawn tags"),
    ("dados, em", "dados, www.example.com em", "drawn tags"),
    ("dados, em", "dados, <https://example.com> em", "drawn tags"),
    ("dados, em", "dados, equipe@example.com em", "drawn tags"),
    ("[dois](docs/example.md)", "![dois](docs/example.md)", "drawn tags"),
    ('(docs/example.md)', '(docs/example.md "Exemplo")', "drawn tags"),
    ("guarda um plano", "guarda *um* plano", "drawn tags"), ("Outro, com", "~~Outro~~, com", "drawn tags"),
    ("1. Um item.", "1. [ ] Um item.", "drawn tags"), ("1. Um item.\n2. Outro", "0. Um item.\n1. Outro", "drawn tags"),
    ("guarda um plano", "guarda [um plano]", "visible brackets")])
def test_what_a_translation_drops_or_changes_is_found(old, new, what):
    assert held(TRANSLATED, ENGLISH) == []
    assert TRANSLATED.count(old) == 1
    assert what in held(TRANSLATED.replace(old, new), ENGLISH)


@pytest.mark.parametrize("english, translated", [
    (ENGLISH,
     TRANSLATED.replace("[`pages/`](pages/STANDING.md)", "[`pages/`][pages]") + "\n[pages]: pages/STANDING.md\n"),
    (ENGLISH.replace("(pages/STANDING.md)", '(pages/STANDING.md "The pages")'),
     TRANSLATED.replace("(pages/STANDING.md)", '(pages/STANDING.md "As páginas")')),
    (ENGLISH.replace("a plan", "a [plan]"), TRANSLATED.replace("um plano", "um [plano]"))])
def test_what_a_translation_writes_its_own_way_is_accepted(english, translated):
    assert held(translated, english) == []


def test_a_drawn_image_with_an_empty_alt_is_found():
    english = ENGLISH.replace("[two]", "![two]")
    assert "an empty alt" in held(TRANSLATED.replace("[dois]", "![&nbsp;]"), english)
    assert "an empty alt" in held(TRANSLATED.replace("[dois]", "![&#8203;]"), english)
    assert "an empty alt" not in held(TRANSLATED.replace("[dois]", "![dois]"), english)


def test_a_link_that_is_only_an_image_shows_its_alt():
    english = ENGLISH.replace("[two](docs/example.md)", "[![two](two.svg)](docs/example.md)")
    assert held(TRANSLATED.replace("[dois](docs/example.md)", "[![dois](two.svg)](docs/example.md)"), english) == []
    for alt in ("", "&nbsp;", "&#847;"):
        planted = TRANSLATED.replace("[dois](docs/example.md)", f"[![{alt}](two.svg)](docs/example.md)")
        assert "a link with no words" in held(planted, english)


@pytest.mark.parametrize("fragment, nothing", [
    ("", True), ("&nbsp;", True), ("&#8203;", True), ("&shy;", True), ("\x7f", True), (FILLERS, True),
    ('<img src="a.png" alt="">', True), ("&#8203;x", False), ("&#847;", True), ("&#65039;", True), ("&#x17B4;", True),
    ("&#xE0100;", True), ("e&#769;", False), ("&#19968;", False)])
def test_what_shows_nothing_is_found(fragment, nothing):
    assert shows_nothing(fragment) == nothing


@pytest.mark.parametrize("name", TRANSLATIONS)
def test_a_translation_opens_with_the_mark_and_one_quoted_paragraph(name):
    assert head_faults(name, read(name)) == []


@pytest.mark.parametrize("planted", [
    "> Tradução do [README](README.md) e de [docs](docs/example.md).\n",
    "> ![a](a.png) Tradução do [README](README.md).\n", "> # Tradução do [README](README.md)\n",
    "> Tradução do [README](README.md).\n>\n> Outro parágrafo.\n",
    "> Tradução do <b>[README](README.md)</b>.\n", "> Tradução do README.\n"])
def test_a_head_that_holds_more_or_less_is_found(planted):
    assert head_faults("README.pt-BR.md", TRANSLATED) == []
    quote = "> Tradução do [README em inglês](README.md), que vale onde divergirem.\n"
    assert head_faults("README.pt-BR.md", TRANSLATED.replace(quote, planted)) != []


@pytest.mark.parametrize("name", READMES)
def test_each_readme_opens_with_the_logo_and_the_bar(name):
    found = opening(read(name))
    assert found and found[1] == BAR, f"{name} does not open with the logo block, a blank line and the bar"


def test_the_bar_names_each_translation_and_no_other():
    assert re.findall(r'href="([^"]+)"', BAR) == READMES
    assert readmes(path.name for path in ROOT.iterdir()) == sorted(TRANSLATIONS)
    assert readmes([*READMES, "readme.fr.md"]) != sorted(TRANSLATIONS)
    lower = ENGLISH.replace(f"\n{BAR}", f"\nA paragraph.\n\n{BAR}")
    assert opening(ENGLISH)[1] == BAR and not (opening(lower) and opening(lower)[1] == BAR)


def test_each_translation_is_a_door():
    """The front door checks each translation's links, as a reader opens it from the root."""
    assert set(TRANSLATIONS) <= set(DOORS)


@pytest.mark.parametrize("name", READMES)
def test_the_renderer_draws_no_stray_mark(name):
    assert stray(read(name)) == []


@pytest.mark.parametrize("text, seen", [
    ("**状态：早期。**目前", True), ("目前**“早期”**状态", True), ("[链接]（docs/x.md）", True),
    ("A snake_case word.", True), ("[a link](docs/x.md", True), ("**状态：早期。** 目前", False),
    ("A *word* and a `snake_case` span.", False), ("A note.[^1] And more.", True),
    ("A note.[^1] And more.\n\n[^1]: Its text.", False), ("A [link][none] here.", True), ("An ![image][] here.", True),
    ("A [link][x] here.\n\n[x]: docs/x.md", False)])
def test_a_stray_mark_is_found(text, seen):
    assert bool(stray(text)) == seen


def test_the_chinese_breaks_no_line_between_wide_characters():
    assert wide_breaks(read("README.zh-CN.md")) == []


@pytest.mark.parametrize("text, seen", [
    ("**状态：早期。**\n目前", True), ("目前，\n状态", True), ("目前“\n状态", True),
    ("目前\nstatus", False), ("段一。\n\n段二", False), ("目前\n`x`", False), ("- 一项\n- 二项", False),
    ("status\n状\n态。", True), ("目前…\n—状态", True), ("目前”\n“状态", True), ("café\nà la", False), ("2×\n×3", False),
    ("目前\nα", False), ("目前\nécrit", False), ("三\n×四", True), ("步骤\n①", True), ("Ⅰ\n目前", True),
    ("目前…\n→状态", True), ("步骤①\n②完成", True), ("目前\n©", False), ("30°\n±2", False), ("2×\n→3", False),
    ("Wait…\n“Hello”", False), ("“\n★", False)])
def test_a_line_broken_between_wide_characters_is_found(text, seen):
    assert bool(wide_breaks(text)) == seen
