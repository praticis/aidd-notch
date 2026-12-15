"""The front door's reader against the pinned renderer, which says what is code, an HTML block and a definition: a link
a browser follows is read, wherever the page writes it, and a link shown as code is none."""
import os
import re
import sys
import threading
from pathlib import Path

import doors
import pytest
from doors import OWN, anchors, broken, read, targets
from test_doc_translations import ENGLISH, PAIR, TRANSLATED
from test_front_door import DOORS, FORMS, headings, sections
from translations import decoded, misrouted, unmarked

from aidd_notch import render
from aidd_notch.store import Refused

# A browser follows each to `nope.md`, which no file is. In an HTML block a backtick is a character; a fence closes at
# one as long or longer, indented or not; a code span closes at a run of backticks of its own length; a definition is
# one in a quote, in a list, and by a label in two lines, in backticks or with an escaped bracket; and a quote's `>`
# is no part of a tag written in two of its lines.
FOLLOWED = [
    '<div>\n`x <a href="nope.md">y</a>`\n</div>\n', "```\ncode\n````\n\n[a](nope.md)\n\n```\nmore\n```\n",
    " ```\ncode\n```\n\n[a](nope.md)\n\n```\nx\n```\n", "[a\nb]\n\n[a\nb]: nope.md\n", "[a](nope.md)\n",
    "[a]\n\n[a]:\nnope.md\n", "`` ` `` [x](nope.md) `y`\n", "a ``` [x](nope.md) `y`\n", "\\` [x](nope.md) `y`\n",
    "`a\nb` [x](nope.md) `c`\n", "```\ncode\n  ```\n\n[a](nope.md)\n\n```\ny\n```\n", "```x`y\n[a](nope.md)\n```\nz\n```\n",
    "~~~\ncode\n~~~~\n\n[a](nope.md)\n\n~~~\ny\n~~~\n", "<div>\n```\n</div>\n\n[a](nope.md)\n\n```\ny\n```\n",
    "<!--\n```\n-->\n\n[a](nope.md)\n\n```\ny\n```\n", '<pre>\n`<a href="nope.md">y</a>`\n</pre>\n',
    '<span>\n`<a href="nope.md">y</a>`\n</span>\n', '<div>`<a href="nope.md">y</a>`</div>\n',
    'a <span title="`"></span> <a href="nope.md">x</a> <span title="`"></span>\n',
    "<pre>\n\n```\n\n</pre>\n\n[a](nope.md)\n\n```\ny\n```\n", '[a]\n\n[a]: nope.md "t"\n', '[a]\n\n[a]: nope.md\n"t"\n',
    "[a]\n\n[a]: <nope.md>\n", "[a]\n\n[a]: <README.md nope.md>\n", "[a](<README.md nope.md>)\n",
    "[a\\]b]\n\n[a\\]b]: nope.md\n", "> [a]: nope.md\n\n[a]\n", "- [a]: nope.md\n\n[a]\n", "[`a`]\n\n[`a`]: nope.md\n",
    "[a]\n\n[a]: `nope.md`\n", "[a](`nope.md`)\n", '> <div>\n> <a\n> href="nope.md">x</a>\n> </div>\n',
    '> see <a\n> href="nope.md">x</a>\n', '> <img\n> src="nope.svg" alt="x">\n']
# The renderer draws no link of these, and a browser follows none: code in a fence, closed or not, in a quote or in a
# list, and in a span of two lines; Markdown in an HTML block; a definition that a paragraph's line is no start of, or
# that no link uses; and code that is no HTML, a tag shown as an example, or a `<` in a sentence with no address.
SHOWN = [
    "```\n[a](nope.md)\n```\n", "`a\n[x](nope.md) b`\n", "> ```\n> [a](nope.md)\n> ```\n", "- ```\n  [a](nope.md)\n  ```\n",
    "```\n[a](nope.md)\n", "> ```\n> x\n```\n\n[a](nope.md)\n\n```\n", "<div>\n[a](nope.md)\n</div>\n",
    "[a]\ntext\n[a]: nope.md\n", "[a]: nope.md\n", "```sh\ncat <<EOF\nhello\nEOF\n```\n", "```sh\nwc -l <file\n```\n",
    "Compare `a <b c` and more.\n", 'Write `<a href="nope.md">x</a>`.\n', f"`{OWN}blob/main/nope.md`\n",
    "When a <b c, it holds.\n"]
# A browser follows none of these either, and each is refused all the same: the HTML the renderer keeps is read tag
# by tag, in a comment, an instruction, a declaration or a CDATA section too.
KEPT = ['<!-- <a href="nope.md">x</a> -->\n', '<?x <a href="nope.md">x</a> ?>\n', '<!X <a href="nope.md">x</a>>\n',
        '<![CDATA[ <a href="nope.md">x</a> ]]>\n']


@pytest.mark.parametrize("text", [*FOLLOWED, *KEPT])
def test_a_link_a_browser_follows_is_found_wherever_it_is_written(text):
    lost = broken("README.md", text=text)
    assert lost and all(line.endswith(": no such file") for line in lost)


@pytest.mark.parametrize("text", SHOWN)
def test_a_link_shown_as_code_or_as_words_is_none(text):
    assert broken("README.md", text=text) == []


def follows(text):
    """Whether the reader reads, in order, each link and image the pinned renderer draws of a text, but a footnote's
    own."""
    seen = iter(targets(text))
    return all(decoded(drawn) in seen for drawn in re.findall(
        r'<(?:a href|img src)="([^"]*)"(?! (?:id|class)=)', render.draw(text)))


@pytest.mark.parametrize("name", [*DOORS, "AGENTS.md", FORMS[-1]])
def test_each_link_the_pinned_renderer_draws_of_a_page_is_read(name):
    assert follows(read(name))


def test_each_link_the_pinned_renderer_draws_of_a_case_is_read():
    assert [text for text in (*FOLLOWED, *SHOWN, *KEPT) if not follows(text)] == []


def test_the_page_read_is_the_pinned_renderers_with_its_html_kept():
    # Where a text writes no HTML, the two draws are one page, with the tool's extensions: autolinks, tables, struck
    # words and tasks.
    extended = "See https://example.com/a and www.example.com.\n\n| a |\n| - |\n| [b](nope.md) |\n\n~~c~~\n\n- [ ] d\n"
    for text in (*FOLLOWED, *SHOWN, *KEPT, extended):
        assert "raw HTML omitted" in render.draw(text) or doors.whole(text) == render.draw(text)
    assert doors.whole('<div>\n`<a href="nope.md">y</a>`\n</div>\n') == '<div>\n`<a href="nope.md">y</a>`\n</div>\n'
    assert render.draw('<div>\n`<a href="nope.md">y</a>`\n</div>\n') == "<!-- raw HTML omitted -->\n"


@pytest.mark.skipif(sys.platform != "linux", reason="current RSS requires Linux /proc/self/statm")
def test_the_page_read_keeps_no_memory_of_its_draws():
    # The wheel's own call keeps each page's tree, some 50 KiB of the README's: 2,000 reads would hold 100 MiB.
    def resident():
        return int(Path("/proc/self/statm").read_text().split()[1]) * os.sysconf("SC_PAGE_SIZE")
    text = read("README.md")
    doors.whole(text)
    before = resident()
    for _ in range(2000):
        doors.whole(text)
    assert resident() - before < 8 * 1024 * 1024


def test_the_page_read_leaves_the_tools_draw_safe():
    # The page read swaps the renderer's options for its own draw: after it, in a failure too, the tool's draw drops the
    # HTML again; and with another thread alive, which could draw meanwhile with the HTML kept, it refuses.
    raw = "<div>\nx\n</div>\n"
    assert doors.whole(raw) == raw and render.draw(raw) == "<!-- raw HTML omitted -->\n"
    with pytest.raises(Refused):
        doors.whole("a \ud800 b")
    assert render.draw(raw) == "<!-- raw HTML omitted -->\n"
    alive = threading.Event()
    other = threading.Thread(target=alive.wait)
    other.start()
    try:
        with pytest.raises(RuntimeError, match="no other thread"):
            doors.whole(raw)
    finally:
        alive.set()
        other.join()
    assert doors.whole(raw) == raw and render.draw(raw) == "<!-- raw HTML omitted -->\n"


def test_an_address_is_read_as_a_browser_reads_it():
    assert targets("[a](<README.md>) [b](a\\(b\\).md) [c](x.md?a=1&b=2) [d](<a b.md>) [e](a%20b.md)\n") == [
        "README.md", "a(b).md", "x.md?a=1&b=2", "a b.md", "a b.md"]
    assert broken("README.md", text="[a](<README.md>)\n") == []
    # A code span is escaped where it is drawn; an escaped tag is words, and its address is read after the page's.
    assert targets('`<a href="a.md">` and <a href="b.md">b</a> and \\<a href="c.md">\n') == ["b.md", "c.md"]


# In a sentence the pinned renderer draws each as words, and GitHub may keep it for a browser to read: its address is
# read all the same, and one in a form not read is refused.
@pytest.mark.parametrize("written, lost", [
    ('see <a href="nope.md"title="t">x</a>', "no such file"), ('\\<a href="nope.md">x</a>', "no such file"),
    ("<a href=>a</a>", 'write it href="…"')])
def test_an_address_in_a_tag_drawn_as_words_is_read(written, lost):
    assert [line.rpartition(": ")[2] for line in broken(PAIR[1], text=f"{written}\n")] == [lost]


def test_a_bare_link_among_the_words_of_an_html_block_is_read():
    assert broken("README.md", text=f"<div>\nSee {OWN}blob/main/nope.md\n</div>\n") == [
        f"README.md: {OWN}blob/main/nope.md: no such file"]
    assert broken("README.md", text=f"<div>\nSee {OWN}blob/main/AGENTS.md\n</div>\n") == []


def test_a_heading_is_one_the_pinned_renderer_draws():
    # A fence closes at a longer one: the heading after it is one, and the line of the last block is code.
    assert anchors("```\ncode\n````\n\n## Real\n\n```\n# Shown\n```\n") == ["real"]
    assert anchors("Title\n=====\n\n> ## Quoted\n\n- ## Listed\n\n## A [link](x.md), `code` &amp; *more* #\n") == [
        "title", "quoted", "listed", "a-link-code--more"]
    assert anchors("<h2>Written</h2>\n\n## Drawn\n") == ["drawn"]


@pytest.mark.parametrize("text, drawn", [
    ("```\n## Ghost\n````\n", False), ("<div>\n# Ghost\n</div>\n", False), ("<!--\n# Ghost\n-->\n", False),
    ("Ghost\n=====\n", True), ("> ## Ghost\n", True)])
def test_a_heading_has_an_anchor_only_where_the_renderer_draws_it(text, drawn):
    assert ("ghost" in anchors(text)) == drawn


def test_a_heading_in_backticks_in_an_html_block_is_seen():
    assert headings("<div>\n`<h2>More</h2>`\n</div>\n") == ["## More"]
    assert headings("`<h2>More</h2>`\n") == []


def test_a_footnotes_own_links_are_none():
    text = "A note.[^1]\n\n[^1]: Its text.\n"
    assert targets(text) == []
    # A link written by hand to a footnote is a link as another: no heading has its anchor.
    assert targets(text.replace("note.", "note, [x](#fn-1).")) == ["#fn-1"] and "fn-1" not in doors.slugs(text)


def test_a_translations_html_link_between_backticks_is_compared():
    english = ENGLISH + '\n<div>\n`x <a href="state.md">the state</a>`\n</div>\n'
    translated = unmarked(TRANSLATED) + '\n<div>\n`x <a href="state.md">o estado</a>`\n</div>\n'
    assert misrouted(*PAIR, translated, english) == []
    assert misrouted(*PAIR, translated.replace('"state.md"', '"../state.md"'), english) == [
        f"{PAIR[1]}: ../state.md where state.md"]


def test_a_translations_link_after_a_longer_closing_fence_is_compared():
    block = "\n```\ncode\n````\n\n[x]({})\n\n```\nmore\n```\n"
    english, translated = ENGLISH + block.format("state.md"), unmarked(TRANSLATED) + block
    assert misrouted(*PAIR, translated.format("state.md"), english) == []
    assert misrouted(*PAIR, translated.format("../state.md"), english) == [f"{PAIR[1]}: ../state.md where state.md"]


def test_a_translations_link_out_of_its_place_among_the_html_is_found():
    english = ENGLISH + '\n[a](state.md) <a href="values.md">b</a>\n'
    translated = unmarked(TRANSLATED)
    assert misrouted(*PAIR, translated + '\n[a](state.md) <a href="values.md">b</a>\n', english) == []
    assert misrouted(*PAIR, translated + '\n<a href="values.md">b</a> [a](state.md)\n', english) == [
        f"{PAIR[1]}: values.md where state.md", f"{PAIR[1]}: state.md where values.md"]


def test_a_forms_yaml_is_read_as_written():
    # No renderer here draws a form, whose Markdown is indented as a page's code is: each address counts, in code too.
    assert broken(FORMS[0], False, f'  - url: "{OWN}blob/main/no-such-file.md"\n') == [
        f"{FORMS[0]}: {OWN}blob/main/no-such-file.md: no such file"]
    assert broken(FORMS[0], False, f'  - url: "{OWN}blob/main/AGENTS.md{chr(0xA0)}x"\n') == [
        f"{FORMS[0]}: {OWN}blob/main/AGENTS.md{chr(0xA0)}x: no such file"]
    deep = ("      value: |\n        Text.\n\n        [a](AGENTS.md), `[b](README.md)` and\n\n        [c]: SECURITY.md\n"
            "        [d]:\n          CONTRIBUTING.md\n")
    assert [line.rpartition(": ")[2] for line in broken(FORMS[0], False, deep)] == [
        "not a link of this repository by its full address"] * 4
    section = f"{OWN}blob/main/AGENTS.md#principles"
    assert sections(FORMS[0], f"      value: |\n        See {section} for more.\n") == [section]
