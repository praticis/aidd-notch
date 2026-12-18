"""The README's translations: each names, by its git blob, the English it follows, and holds the English's code, link
targets, drawn tags and centered blocks; each README opens with the logo and the bar of the four languages; and what
the pinned renderer draws of each shows no stray mark, nor, in Chinese, a line broken between two wide characters."""
import html
import re
import unicodedata
from collections import Counter

import pytest
from doors import ROOT, read, targets
from test_front_door import DOORS
from translations import (BAR, CENTERED, FILLERS, PRE, SOURCES, blank_alts, blob, brackets, centered, decoded, head,
                          headless, lone_return, mapped, mark, opening, readmes, shows_nothing, spans, stray, unmarked,
                          wordless)

from aidd_notch import render

TRANSLATIONS = ["README.pt-BR.md", "README.es.md", "README.zh-CN.md"]
READMES = ["README.md", *TRANSLATIONS]


def drift(name, text, english, source="README.md"):
    """Why a translation does not follow the English it names, and how to see what changed."""
    old, new = mark(text, source), blob(english)
    if not old:
        return [f"{name}: no mark of {source}, the English it follows, where its mark goes"]
    # Only a README has the bar, whose change alone touches no sentence.
    unless = " unless only the bar changed" if source == "README.md" else ""
    return [] if old == new else [
        f"{name} follows {source} at {old}, and {source} is now {new}: commit {source} (in a shallow clone, run "
        f"`git fetch --unshallow`), see what changed with `git diff {old} {new}`, carry it into {name} and mark it "
        f"{new}, with a review by an agent expert in its language{unless}, or ask a maintainer to"]


def tags(page, route=lambda target: target):
    """Each tag of a drawn page in order, with its attributes, and each piece of HTML that the pinned renderer omits and
    GitHub shows, `<!-- raw HTML omitted -->`: an `alt` or a `title` is a reader's words, so only its value is free; a
    code block counts as one tag, and a code span as none, since `spans` counts them. An address is read as a browser
    reads it, and, given a route, as the one a translation must have in its place."""
    found = [re.sub(r'\b(alt|title)="[^"]*"', r'\1=""', tag) for tag in re.findall(
        r"<(?!/?code\b)[^>]*>", PRE.sub("<pre>", page))]
    return [re.sub(r'\b(href|src)="([^"]*)"', lambda m: f'{m[1]}="{route(decoded(m[2]))}"', tag) for tag in found]


def held(text, english, pair=None):
    """What a translation, its head or its mark and note taken out, does not hold of the English: its link targets are
    counted, not ordered, since a link written by reference is found after the inline ones, and the drawn tags hold
    their order. Given the pages and the language a translation is of, each target of the English, outside its
    centered blocks, which are held whole, is the one the translation must have there."""
    mine = unmarked(text) if pair and pair[0] != "README.md" else headless(text)
    route = (lambda target: target) if pair is None else (lambda target: mapped(*pair, target))
    page, model = render.draw(mine), render.draw(english)
    wrong = {"code blocks": PRE.findall(page) != PRE.findall(model), "code spans": spans(page) != spans(model),
             "link targets": Counter(targets(CENTERED.sub("", mine)))
             != Counter(map(route, targets(CENTERED.sub("", english)))),
             "drawn tags": tags(page) != tags(model, route),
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
                            "changed, or ask a maintainer to")
    # An editor that writes CRLF changes no word, and `read_text` reads it as git stores it.
    (tmp_path / "README.md").write_bytes(ENGLISH.replace("\n", "\r\n").encode())
    assert drift("README.pt-BR.md", TRANSLATED, (tmp_path / "README.md").read_text(encoding="utf-8")) == []


@pytest.mark.parametrize("name", SOURCES)
def test_the_english_has_no_lone_carriage_return(name):
    assert not lone_return((ROOT / name).read_bytes())


def test_a_lone_carriage_return_is_found():
    assert lone_return(b"a\rb") and lone_return(b"a\r") and not lone_return(b"a\r\nb")


@pytest.mark.parametrize("name", TRANSLATIONS)
def test_a_translation_holds_the_englishs_code_links_and_blocks(name):
    assert held(read(name), read("README.md"), ("README.md", name, name.split(".")[1])) == []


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
