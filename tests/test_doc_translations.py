"""The documentation's translations: each page of `docs/`, the contributing guide and the security policy, in each
language of the README's bar, in its folder of `docs/`; each names by its git blob the English it follows, and holds
its English's code, skeleton and links, each link to the page of its language where there is one; each opens with its
glossary's note, marks a link to a page only in English, and follows its glossary."""
import re
import unicodedata

import pytest
from doors import DOCS, LANGS, ROOT, anchors, broken, index, read, targets, translations_in
from test_front_door import DOORS, MACHINE
from test_translations import drift, held, wide_breaks
from translations import (BAR, FIXED, avoided, blob, body, counterpart, glossary, glossary_faults, misrouted,
                          note_faults, pairs, stray, unmarked, unmarked_links)

PAIRS = pairs()
PAGES = [pair for pair in PAIRS if pair[0] != "README.md"]


def missing(files):
    """The translations the pages of the bar's languages lack, and the pages in a language's folder with no English."""
    want = {translation for _, translation, _ in PAIRS}
    return sorted(f"{name}: missing" for name in want - set(files)) + sorted(
        f"{name}: no English page" for name in set(files) - want)


def written(root=ROOT):
    return [*(name for name in (f"README.{lang}.md" for lang in LANGS) if (root / name).exists()),
            *translations_in(root)]


def test_each_source_has_its_translation_in_each_language():
    assert missing(written()) == []
    # A folder of `docs/` is a language of the bar: another one's pages would be read as English pages.
    assert [folder.name for folder in (ROOT / "docs").iterdir() if folder.is_dir() and folder.name not in LANGS] == []


def test_a_missing_or_stray_translation_is_found():
    every = [translation for _, translation, _ in PAIRS]
    assert missing(every) == []
    assert missing([name for name in every if name != "docs/pt-BR/state.md"]) == ["docs/pt-BR/state.md: missing"]
    assert missing([*every, "docs/pt-BR/extra.md"]) == ["docs/pt-BR/extra.md: no English page"]


def foreign(names):
    """The files of `docs/` that are neither a page in `.md` nor a language's glossary: a page in another case or
    extension, `.MD` or `.markdown`, is one no test reads, and GitHub draws it all the same."""
    return [name for name in names if not re.fullmatch(r"docs/(?:[^/]+/)*[^/]+\.md|docs/[^/]+/glossary\.toml", name)]


def files(root=ROOT):
    return sorted(path.relative_to(root).as_posix() for path in (root / "docs").rglob("*") if path.is_file())


def test_docs_holds_only_pages_and_glossaries(tmp_path):
    assert foreign(files()) == []
    for name in ("docs/a.md", "docs/pt-BR/glossary.toml", "docs/pt-BR/y.MD", "docs/y.markdown"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("# y\n", encoding="utf-8")
    assert foreign(files(tmp_path)) == ["docs/pt-BR/y.MD", "docs/y.markdown"]


def test_a_page_deeper_in_a_language_folder_is_read(tmp_path):
    for name in ("README.pt-BR.md", "docs/pt-BR/check.md", "docs/pt-BR/sub/x.md"):
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        (tmp_path / name).write_text("# x\n", encoding="utf-8")
    assert written(tmp_path) == ["README.pt-BR.md", "docs/pt-BR/check.md", "docs/pt-BR/sub/x.md"]
    assert "docs/pt-BR/sub/x.md: no English page" in missing(written(tmp_path))


def test_each_translation_is_a_door():
    assert {translation for _, translation, _ in PAIRS} <= set(DOORS)


@pytest.mark.parametrize("source, name, lang", PAGES)
def test_each_translation_names_the_blob_of_its_english(source, name, lang):
    assert drift(name, read(name), read(source), source) == []


ENGLISH = ("# What `check` finds\n\n[← Contents](../README.md#contents)\n\n"
           "- **The shape:** a key the format does not know ([What a value may hold](values.md)).\n"
           "- **The rules:** see [the state](state.md).\n")
NOTE = "> Esta página é uma tradução do [original em inglês](../check.md); onde os dois divergirem, vale o inglês.\n"
TRANSLATED = (f"<!-- translation of docs/check.md, git blob {blob(ENGLISH)} -->\n\n# O que o `check` encontra\n\n"
              f"[← Conteúdo](../../README.pt-BR.md#conteúdo)\n\n{NOTE}\n"
              "- **A forma:** uma chave que o formato não conhece ([O que um valor pode conter](values.md)).\n"
              "- **As regras:** veja [o estado](state.md).\n")
PAIR = ("docs/check.md", "docs/pt-BR/check.md", "pt-BR")


def test_a_page_that_does_not_follow_its_english_is_found():
    assert drift(PAIR[1], TRANSLATED, ENGLISH, PAIR[0]) == []
    [message] = drift(PAIR[1], TRANSLATED, ENGLISH + "- A new line.\n", PAIR[0])
    assert message.startswith(f"{PAIR[1]} follows docs/check.md at {blob(ENGLISH)}")
    assert "`git fetch --unshallow`" in message
    # A page with no bar hears nothing of it: only a README's change to the bar alone needs no review.
    assert "only the bar" not in message and message.endswith("expert in its language, or ask a maintainer to")
    other = TRANSLATED.replace("of docs/check.md", "of docs/state.md")
    assert drift(PAIR[1], other, ENGLISH, PAIR[0]) == [f"{PAIR[1]}: no mark of docs/check.md, the English it follows, "
                                                       "where its mark goes"]


@pytest.mark.parametrize("source, name, lang", PAGES)
def test_a_translation_holds_its_englishs_code_and_skeleton(source, name, lang):
    assert held(read(name), read(source), (source, name, lang)) == []


@pytest.mark.parametrize("old, new, what", [
    ("- **As regras:** veja [o estado](state.md).\n", "", "drawn tags"),
    ("(values.md)", "(../values.md)", "link targets"),
    ("(values.md)", "(./values.md)", "link targets"), ("`check` encontra", "verificar encontra", "code spans")])
def test_what_a_translated_page_drops_or_changes_is_found(old, new, what):
    assert held(TRANSLATED, ENGLISH, PAIR) == []
    assert what in held(TRANSLATED.replace(old, new), ENGLISH, PAIR)


@pytest.mark.parametrize("source, name, lang", PAIRS)
def test_a_translation_links_the_same_page_or_its_translation(source, name, lang):
    assert misrouted(source, name, lang, body(read(name), source), read(source)) == []


OWNED = "https://github.com/praticis/aidd-notch/blob/main/docs/"
TREE = "https://github.com/praticis/aidd-notch/tree/main/docs/"


SIGNED = ENGLISH.replace("(state.md)", "(state.md) ![a sign](sign.svg)")


@pytest.mark.parametrize("english, old, new, fault", [
    (ENGLISH, "(values.md)", "(../values.md)", True), (ENGLISH, "(values.md)", "(./values.md)", True),
    (ENGLISH, "#conteúdo", "#início-rápido", True), (ENGLISH, "(state.md)", "(state.md#x)", True),
    (ENGLISH, "[o estado](state.md)", "[o estado][e]\n\n[e]: state.md\n", False),
    (ENGLISH.replace("(state.md)", f"({OWNED}state.md)"), "(state.md)", f"({OWNED}state.md)", True),
    (ENGLISH.replace("(state.md)", f"({OWNED}state.md)"), "(state.md)", f"({OWNED}pt-BR/state.md)", False),
    (ENGLISH.replace("[the state](state.md)", '<a href="state.md">the state</a>'), "[o estado](state.md)",
     '<a href="../state.md">o estado</a>', True),
    (ENGLISH.replace("[the state](state.md)", '<a href="state.md">the state</a>'), "[o estado](state.md)",
     '<a href="state.md">o estado</a>', False),
    # The English's own form stays where the page moves: its `./` here; and an image's address is a link too.
    (ENGLISH.replace("(values.md)", "(./values.md)"), "(values.md)", "(./values.md)", False),
    (ENGLISH.replace("(values.md)", "(./values.md)"), "(values.md)", "(values.md)", True),
    (SIGNED, "(state.md)", "(state.md) ![um sinal](sign.svg)", True),
    (SIGNED, "(state.md)", "(state.md) ![um sinal](../sign.svg)", False),
    # HTML in another form than `href="…"` is read all the same, on both sides.
    (ENGLISH.replace("[the state](state.md)", "<a href = 'state.md'>the state</a>"), "[o estado](state.md)",
     "<a href = '../state.md'>o estado</a>", True),
    (ENGLISH.replace("[the state](state.md)", "<a href = 'state.md'>the state</a>"), "[o estado](state.md)",
     "<a href = 'state.md'>o estado</a>", False),
    # A full link that leads to no page of a language stays as its English writes it, its trailing `/` too.
    (ENGLISH.replace("(state.md)", f"({TREE})"), "(state.md)", f"({TREE})", False),
    (ENGLISH.replace("(state.md)", f"({TREE})"), "(state.md)", f"({TREE[:-1]})", True)])
def test_a_link_that_is_not_the_one_its_english_must_have_there_is_found(english, old, new, fault):
    assert misrouted(*PAIR, unmarked(TRANSLATED), ENGLISH) == []
    assert TRANSLATED.count(old) == 1
    assert bool(misrouted(*PAIR, unmarked(TRANSLATED.replace(old, new)), english)) == fault


@pytest.mark.parametrize("anchor, lost", [("#conteúdo", []), ("#conte%C3%BAdo", []), ("#conte&uacute;do", []),
                                          ("#conte%C3%BA", ["no such heading"])])
def test_an_anchor_is_read_as_a_browser_reads_it(anchor, lost):
    # The pinned renderer writes every anchor encoded, and a browser reads it back: the link check reads the links as
    # the renderer draws them, so an anchor encoded or written with an entity leads where the raw one does.
    assert [line.rpartition(": ")[2] for line in broken(PAIR[1], text=f"[a](../../README.pt-BR.md{anchor})")] == lost


@pytest.mark.parametrize("lang", LANGS)
def test_each_readme_translation_links_each_page_of_its_language_once(lang):
    pages = [counterpart(page, lang) for page in DOCS]
    assert index(read(f"README.{lang}.md"), pages, glossary(lang)["fixed"]["contents"]) == []


def test_the_index_of_a_translation_is_read_under_its_heading():
    text = "## Conteúdo\n\n- [A](docs/pt-BR/a.md)\n"
    assert index(text, ["docs/pt-BR/a.md", "docs/pt-BR/b.md"], "Conteúdo") == ["docs/pt-BR/b.md: not in the index"]


@pytest.mark.parametrize("source, name, lang", PAIRS)
def test_each_translation_opens_with_the_note_of_its_glossary(source, name, lang):
    words, text = glossary(lang), read(name)
    assert note_faults(source, name, text, words) == []
    if source in DOCS:
        assert f"[{words['fixed']['back']}](" in text, f"{name} has no link back to its README's index"


WORDS = {"fixed": {"note": NOTE[2:-1].replace("../check.md", "{english}"), "back": "← Conteúdo"}}
TITLE, BACK = "# O que o `check` encontra\n\n", "[← Conteúdo](../../README.pt-BR.md#conteúdo)\n\n"


@pytest.mark.parametrize("moved", [
    TRANSLATED.replace(f"{TITLE}{BACK}{NOTE}\n", f"{NOTE}\n{TITLE}{BACK}"),
    TRANSLATED.replace(f"{NOTE}\n", "").replace(").\n- **As", f").\n\n{NOTE}\n- **As"),
    TRANSLATED.replace(f"{BACK}{NOTE}\n", f"{NOTE}\n{BACK}"),
    # After a link back in other words than the glossary's, the note is not after the link back.
    TRANSLATED.replace("[← Conteúdo]", "[← Índice]")])
def test_a_note_out_of_its_place_is_found(moved):
    assert moved != TRANSLATED and moved.count(NOTE) == 1
    assert note_faults(*PAIR[:2], moved, WORDS) != []


def test_a_guides_note_goes_right_after_its_title():
    note = "> " + WORDS["fixed"]["note"].format(english="../../CONTRIBUTING.md") + "\n"
    top = f"<!-- translation of CONTRIBUTING.md, git blob {'0' * 40} -->\n\n"
    pair = ("CONTRIBUTING.md", "docs/pt-BR/CONTRIBUTING.md")
    assert note_faults(*pair, f"{top}# Como contribuir\n\n{note}\nTexto.\n", WORDS) == []
    assert note_faults(*pair, f"{top}{note}\n# Como contribuir\n\nTexto.\n", WORDS) != []


@pytest.mark.parametrize("old, new", [
    (NOTE, NOTE.replace("inglês.\n", "inglês. Revisada em 12 de dezembro de 2026.\n")),
    (NOTE, f"{NOTE}> Traduzida e revisada por agentes de IA.\n"), (NOTE, "> Tradução do original.\n"),
    (NOTE, NOTE.replace("../check.md", "check.md"))])
def test_a_note_that_says_more_or_other_is_found(old, new):
    assert note_faults(*PAIR[:2], TRANSLATED, WORDS) == []
    assert note_faults(*PAIR[:2], TRANSLATED.replace(old, new), WORDS) != []


@pytest.mark.parametrize("source, name, lang", PAIRS)
def test_a_link_to_a_page_only_in_english_says_so(source, name, lang):
    assert unmarked_links(name, read(name), glossary(lang)["fixed"]["only_in_english"]) == []


GUIDE = ("As regras estão no [`AGENTS.md`](../../AGENTS.md) (em inglês). Veja [o estado](state.md) e o "
         "[aviso](https://github.com/praticis/aidd-notch/security/advisories/new).\n")


@pytest.mark.parametrize("text, marker, faults", [
    (GUIDE, "(em inglês)", 0), (GUIDE.replace(" (em inglês)", ""), "(em inglês)", 1),
    (GUIDE.replace("(state.md)", "(state.md) (em inglês)"), "(em inglês)", 1),
    (GUIDE.replace("new).\n", "new) (em inglês).\n"), "(em inglês)", 1),
    ("规则在 [`AGENTS.md`](../../AGENTS.md)（英文）。\n", "（英文）", 0), ("规则在 [`AGENTS.md`](../../AGENTS.md)。\n", "（英文）", 1)])
def test_a_link_to_english_with_no_mark_or_a_mark_elsewhere_is_found(text, marker, faults):
    assert len(unmarked_links("docs/pt-BR/CONTRIBUTING.md", text, marker)) == faults


def test_the_glossaries_agree_and_are_followed():
    glossaries = {lang: glossary(lang) for lang in LANGS}
    assert glossary_faults(glossaries) == []
    for lang, words in glossaries.items():
        assert f'README.{lang}.md">{words["fixed"]["language"]}</a>' in BAR, f"{lang}: not the bar's name"
    assert [(name, avoided(lang, read(name), glossaries[lang])) for _, name, lang in PAIRS
            if avoided(lang, read(name), glossaries[lang])] == []


FULL = {key: "x" for key in FIXED}


def test_a_glossary_that_disagrees_or_a_word_to_avoid_seen_is_found():
    chinese = {"fixed": FULL, "term": [{"en": "project", "use": "项目"}, {"en": "item", "use": "条目", "avoid": ["项"]}]}
    assert glossary_faults({"zh-CN": chinese}) == ["zh-CN: 项 is part of a word to use"]
    other = {"fixed": dict(list(FULL.items())[1:]), "term": [{"en": "project", "use": "projeto"}]}
    assert len(glossary_faults({"zh-CN": chinese, "pt-BR": other})) == 3
    card = {"term": [{"en": "card", "use": "ficha", "avoid": [unicodedata.normalize("NFD", "cartão")]}]}
    assert avoided("pt-BR", "Cartão de execução.\n", card) == [card["term"][0]["avoid"][0]]
    assert avoided("es", "[Cómo se cierra un ítem](../../AGENTS.md#how-an-item-closes)\n",
                   {"term": [{"en": "item", "use": "ítem", "avoid": ["item"]}]}) == []
    assert avoided("zh-CN", "这个执行卡片\n", {"term": [{"en": "card", "use": "执行卡", "avoid": ["卡片"]}]}) == ["卡片"]


def translations_and_glossaries():
    return [*(name for _, name, _ in PAIRS), *(f"docs/{lang}/glossary.toml" for lang in LANGS)]


def denormal(names, page=read):
    return [name for name in names if not unicodedata.is_normalized("NFC", page(name))]


def test_each_translation_and_glossary_is_in_nfc():
    assert denormal(translations_and_glossaries()) == []
    assert denormal(["a"], lambda name: unicodedata.normalize("NFD", "Conteúdo")) == ["a"]


@pytest.mark.parametrize("lang", LANGS)
def test_no_glossary_names_the_private_folder_or_a_machine(lang):
    text = read(f"docs/{lang}/glossary.toml")
    assert not re.search(r"\.local\b", text) and not MACHINE.search(text)


@pytest.mark.parametrize("source, name, lang", PAGES)
def test_the_renderer_draws_no_stray_mark_in_a_translated_page(source, name, lang):
    assert stray(read(name)) == []
    assert not lang.startswith("zh") or wide_breaks(read(name)) == []


@pytest.mark.parametrize("key", ["language", "contents", "back", "only_in_english", "note"])
def test_a_glossary_that_lacks_a_fixed_word_is_found(key):
    words = {"fixed": {name: "x" for name in FIXED if name != key}, "term": []}
    assert glossary_faults({"pt-BR": words}) == [f"pt-BR: no {key} in [fixed]"]


@pytest.mark.parametrize("text, found", [
    ("<a href = \"a.md\">a</a> <a href='b.md'>b</a> <a href=c.md>c</a> <A HREF=\"d.md\">d</A>\n<img src=\n\"e.svg\">\n",
     ["a.md", "b.md", "c.md", "d.md", "e.svg"]),
    ('<a title="a > b" href="x.md">x</a>\n', ["x.md"]),
    # A query string's `href=` is part of an address, not an attribute.
    ("[a](https://example.com/?href=x.md&src=y.md)\n", ["https://example.com/?href=x.md&src=y.md"]),
    # A link of this repository in an attribute is read once, not again as a bare link.
    (f"<a href='{OWNED}state.md'>x</a>\n", [f"{OWNED}state.md"]),
    # Only a tag holds attributes: a Markdown link's address may hold `src=`, and a browser reads an attribute right
    # after a quoted value.
    ("[a](https://example.com/#src=y).\n", ["https://example.com/#src=y"]),
    ('<p><a title="x"href="y.md">y</a></p>\n', ["y.md"]),
    # An autolink is no tag: it is read as a bare link.
    (f"<{OWNED}state.md>\n", [f"{OWNED}state.md"])])
def test_an_html_address_is_read_in_each_form_html_allows(text, found):
    assert targets(text) == found
    assert [line for line in broken(PAIR[1], text=text) if "not read" in line] == []


@pytest.mark.parametrize("written", ["<a href=>a</a>", "<a href= >a</a>", "<a href=`a.md`>a</a>", "<img SRC=>", "<a href=a=b>a</a>"])
def test_an_html_address_in_a_form_not_read_is_found(written):
    name = written.split()[1].split("=")[0]
    assert broken(PAIR[1], text=f"{written}\n") == [f'{PAIR[1]}: {name}= in a form not read: write it '
                                                     f'{name.lower()}="…"']


# A browser reads a tag of an HTML block with a `<` or a lone `=` where an attribute goes, with no `>`, or after a quote
# left open, and follows its links. A sentence's `<b ` in an HTML block is refused too: `&lt;b ` reads the same.
@pytest.mark.parametrize("written, start", [
    ('<a href="nope.md" x=a<b>x</a>', "<a"), ('<a href="nope.md"\n', "<a"), ('<A HREF="nope.md"\n', "<A"),
    ('<a = href="nope.md">x</a>', "<a"), ('<!-- <i title=" --><a href="nope.md">x</a>', "<a"),
    ("When a <b c, it holds.", "<b")])
def test_a_tag_not_read_is_found(written, start):
    assert broken(PAIR[1], text=f"<div>\n{written}\n</div>\n") == [
        f'{PAIR[1]}: {start}: a tag not read: write its attributes name="…" and end it with >']


def test_a_srcset_of_two_candidates_leads_nowhere():
    # Read as one address, it is refused wherever it is, so no translation maps one candidate and not the other.
    logo = "../../.github/assets/logo/signature-"
    srcset = f"{logo}light.svg 1x, {logo}dark.svg 2x"
    assert broken(PAIR[1], text=f'<img srcset="{srcset}" alt="x">\n') == [f"{PAIR[1]}: {srcset}: no such file"]
    assert broken(PAIR[1], text=f'<img srcset="{logo}light.svg" alt="x">\n') == []


def test_an_apostrophe_in_a_links_address_hides_no_attribute():
    text = "[x](https://x.example/#src='../../pyproject.toml#)\n<img src='nope.svg' alt='x'>\n"
    assert broken(PAIR[1], text=text) == [f"{PAIR[1]}: nope.svg: no such file"]


def test_a_spaced_html_address_that_leads_nowhere_is_found():
    assert broken(PAIR[1], text='<a href = "nope.md">x</a>\n') == [f"{PAIR[1]}: nope.md: no such file"]


# A browser parts a tag only at HTML's spaces: at another, such as a no-break space, it reads no link, or another
# address.
@pytest.mark.parametrize("odd", [chr(0xA0), chr(0xB), chr(0x2003), chr(0x3000)])
@pytest.mark.parametrize("written, lost", [
    ('<a{}href="nope.md">x</a>', ""), ('<a{} href="nope.md">x</a>', ""), ('<a title="x"{}href="nope.md">x</a>', ""),
    ('<a href{}="nope.md">x</a>', ""), ("<a href=state.md{}x>x</a>", "no such file"),
    ('<a href={}"state.md">x</a>', 'write it href="…"')])
def test_a_space_html_does_not_count_parts_no_tag(odd, written, lost):
    faults = broken(PAIR[1], text=f"<div>\n{written.format(odd)}\n</div>\n")
    assert [line.rpartition(": ")[2] for line in faults] == ([lost] if lost else [])


@pytest.mark.parametrize("space", [" ", "\t", "\n", "\f", "\r"])
def test_each_space_of_html_parts_a_tag(space):
    assert targets(f'<div>\n<a{space}title="x"{space}href{space}={space}"a.md"{space}>x</a>\n</div>\n') == ["a.md"]
    english = ENGLISH + '\n<div>\n<a href="state.md">the state</a>\n</div>\n'
    translated = TRANSLATED + f'\n<div>\n<a{space}href="state.md">o estado</a>\n</div>\n'
    assert misrouted(*PAIR, unmarked(translated), english) == []
    assert misrouted(*PAIR, unmarked(translated.replace(f"<a{space}", f"<a{chr(0xA0)}")), english) == [
        f"{PAIR[1]}: None where state.md"]


def test_a_repeated_heading_takes_a_number():
    # A link back by the place of a heading reads the anchors in order, a repeat by its number, as GitHub writes it.
    assert anchors("## A\n\n## B\n\n## A\n") == ["a", "b", "a-1"]
