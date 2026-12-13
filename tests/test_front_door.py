"""The repository's front door: the README is an index, a quick start and how it works, and links each page of the
reference in `docs/` once; what the README, the files beside it and the pages of `docs/` point at exists; and what they
show of the examples is what the examples hold and what the tool prints."""
import html
import os
import re
import shlex
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from conftest import run

from aidd_notch import cli, render

ROOT = Path(__file__).resolve().parents[1]
# The reference, a page per section, in any folder under `docs/`.
DOCS = sorted(page.relative_to(ROOT).as_posix() for page in (ROOT / "docs").rglob("*.md"))
# The pages a reader opens from the repository's root, whose relative links resolve against the tree.
DOORS = ["README.md", *sorted(p.name for p in ROOT.glob("README.*.md")), "CONTRIBUTING.md", "SECURITY.md", *DOCS]
# What the README holds, in this order, and no more: the rest is in `docs/`, and the page stays short to read.
HEADINGS = ["## Contents", "## Quick start", "## How it works"]
LINES = 100
# GitHub draws these from the page of a new issue or pull request, where a relative link would not reach the tree.
FORMS = [".github/ISSUE_TEMPLATE/config.yml", ".github/ISSUE_TEMPLATE/defect.yml",
         ".github/ISSUE_TEMPLATE/capability.yml", ".github/pull_request_template.md"]
LOGO = [".github/assets/logo/signature-light.svg", ".github/assets/logo/signature-dark.svg"]
ALT = "aidd-notch logo: a woodpecker head with a notched red crest and a red beak"
OWN = "https://github.com/praticis/aidd-notch/"
# A fenced code block at a line's start, taken out before a page's links and anchors are read; another form stays in.
FENCE = re.compile(r"^(`{3,}|~{3,})([\w-]*)[^\n]*\n(.*?)^\1[ \t]*$", re.S | re.M)
SHELF = "examples/shelf"


def read(name):
    return (ROOT / name).read_text(encoding="utf-8")


def prose(text):
    """The text with its code taken out, fenced or in a span: a link shown as an example is no link."""
    return re.sub(r"`[^`\n]*`", "", FENCE.sub("", text))


def slugs(text):
    """The anchors of a page's headings, by GitHub's rule as best known: lower case, no punctuation but `-` and `_`,
    spaces as `-`, and a number after a repeat."""
    found, seen = set(), {}
    for heading in re.findall(r"^#{1,6}[ \t]+(.+?)[ \t#]*$", FENCE.sub("", text), re.M):
        slug = re.sub(r"[^\w\- ]", "", heading.lower()).replace(" ", "-")
        found.add(slug if slug not in seen else f"{slug}-{seen[slug]}")
        seen[slug] = seen.get(slug, 0) + 1
    return found


def targets(text):
    """Each target of a Markdown link or image, inline or by a reference's definition, of an HTML `href`, `src` or
    `srcset`, and each bare link of this repository."""
    body = prose(text)
    return (re.findall(r"\]\(([^)\s]+)", body) + re.findall(r"^ {0,3}\[(?!\^)[^\]\n]+\]:[ \t]*<?([^\s>]+)", body, re.M)
            + re.findall(r'\b(?:href|src|srcset)="([^"]+)"', body)
            + re.findall(rf"(?<![(\"]){re.escape(OWN)}[^\s)\"'>]+", body))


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
    page."""
    lost = []
    for target in sorted(set(targets(read(name) if text is None else text))):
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


@pytest.mark.parametrize("name", [*DOORS, "AGENTS.md"])
def test_every_link_of_a_door_leads_somewhere(name):
    assert (ROOT / name).is_file()
    assert broken(name) == []


@pytest.mark.parametrize("name", FORMS)
def test_every_link_of_a_form_is_full_and_leads_somewhere(name):
    assert (ROOT / name).is_file()
    assert broken(name, relative=False) == []


# A check that finds nothing in today's files proves nothing until it finds what it is for.
@pytest.mark.parametrize("name, text, lost", [
    ("README.md", "[a](no-such-file.md)", "no such file"),
    ("README.md", '<img src="no-such-image.svg" alt="">', "no such file"),
    ("README.md", "[a](AGENTS.md#no-such-heading)", "no such heading"),
    (FORMS[-1], "[a](AGENTS.md#principles)", "not a link of this repository by its full address"),
    ("README.md", "[a]\n\n[a]: AGENTS.md#no-such-heading", "no such heading"),
    ("README.md", f"[a]\n\n[a]: <{OWN}blob/main/no-such-file.md>", "no such file"),
    (FORMS[-1], f"[a]({OWN}blob/another-branch/AGENTS.md#principles)", "not on main"),
    ("README.md", "[a](docs/no-such-page.md)", "no such file"),
    ("docs/a-page.md", "[a](no-such-page.md)", "no such file"),
    ("docs/a-page.md", "[a](../README.md#no-such-heading)", "no such heading"),
    ("docs/no-such-folder/a-page.md", "[a](../../README.md#no-such-heading)", "no such heading"),
    ("AGENTS.md", "[a](README.md#no-such-heading)", "no such heading"),
])
def test_the_link_check_finds_what_a_link_misses(name, text, lost):
    assert [line.rpartition(": ")[2] for line in broken(name, name not in FORMS, text)] == [lost]


def sections(name, text):
    """The targets of the links of a file, or of a text read as that file, that lead to a heading of AGENTS.md."""
    return [target for target in targets(text) if resolve(name, target) == ROOT / "AGENTS.md"
            and re.search(re.escape("AGENTS.md#") + r"[\w-]+\Z", target)]


@pytest.mark.parametrize("name", ["CONTRIBUTING.md", "SECURITY.md", *FORMS])
def test_a_guide_sends_to_the_sections_of_agents(name):
    assert sections(name, read(name)), "no link to a section of AGENTS.md"


def test_a_section_of_agents_named_but_not_linked_is_no_link():
    # A reader can follow a link, not words; and a form is drawn where a relative link does not reach the tree.
    assert sections("CONTRIBUTING.md", "See AGENTS.md#principles, or `[a](AGENTS.md#principles)`.") == []
    assert sections(FORMS[-1], "[a](AGENTS.md#principles)") == []
    assert sections("CONTRIBUTING.md", "[a](AGENTS.md#principles)") == ["AGENTS.md#principles"]


MACHINE = re.compile(r"/Users/|/home/")


@pytest.mark.parametrize("name", [*DOORS, *FORMS, ".gitattributes"])
def test_nothing_public_names_the_private_folder_or_a_machine(name):
    assert not re.search(r"\.local\b", read(name)) and not MACHINE.search(read(name))


def test_agents_names_no_machine():
    # AGENTS.md names the private folder by rule, to keep it out of the repository; a machine's path it never needs.
    assert not MACHINE.search(read("AGENTS.md"))
    assert MACHINE.search(read("AGENTS.md") + "\nSee /Users/someone/aidd-notch.\n")


def headings(text):
    """Each heading of a page, in order, as `#`s and its words: those the pinned renderer draws, in any form and in any
    container, then those written in HTML, which it omits and GitHub keeps."""
    drawn = re.findall(r"<h([1-6])>(.*?)</h\1>", render.draw(text), re.S)
    written = re.findall(r"<h([1-6])\b[^>]*>(.*?)</h[1-6]>", prose(text), re.S | re.I)
    return [f"{'#' * int(level)} {words.strip()}".rstrip() for level, words in drawn + written]


def test_the_readme_holds_only_an_index_a_quick_start_and_how_it_works():
    assert headings(read("README.md")) == HEADINGS


@pytest.mark.parametrize("planted, seen", [
    ("## More", "## More"), ("### Below", "### Below"), ("More\n====", "# More"), ("More\n----", "## More"),
    ('<h2 align="center">More</h2>', "## More"), ("> ## More", "## More"), ("- ## More", "## More"), ("##", "##"),
])
def test_a_heading_of_any_form_is_seen(planted, seen):
    assert headings(f"{read('README.md')}\n\n{planted}\n")[-1] == seen
    assert headings(f"```\n{planted}\n```\n") == []


def short(text):
    return len(text.splitlines()) <= LINES


def test_the_readme_is_short():
    assert short(read("README.md"))
    assert short("line\n" * 100) and not short("line\n" * 101)


def index(text, pages):
    """What the `## Contents` of a README, read as the pinned renderer draws it, misses of the pages of `docs/`: a page
    it does not link by words a reader sees, or links more than once; a zero-width space still counts as a word. A link
    of another section only has to lead somewhere."""
    section = found(r"<h2>Contents</h2>\n(.*?)(?=<h[1-6]>|\Z)", render.draw(text), "the README has no `## Contents`")
    links = re.findall(r'<a href="([^"]*)"[^>]*>(.*?)</a>', section, re.S)
    files = (resolve("README.md", target) for target, words in links if re.sub(r"<[^>]*>", "", words).strip())
    linked = [file.relative_to(ROOT).as_posix() for file in files
              if file is not None and file.is_relative_to(ROOT / "docs")]
    return ([f"{page}: not in the index" for page in pages if page not in linked]
            + [f"{page}: linked {linked.count(page)} times" for page in pages if linked.count(page) > 1])


@pytest.mark.parametrize("hidden", ["<!-- [B](docs/b.md) -->", "[b]: docs/b.md", "![B](docs/b.md)", "[](docs/b.md)",
                                    "[ ](docs/b.md)", "[&nbsp;](docs/b.md)", "[<!-- B -->](docs/b.md)"])
def test_a_link_the_reader_does_not_see_is_not_in_the_index(hidden):
    assert index(f"## Contents\n\n- [A](docs/a.md)\n\n{hidden}\n", ["docs/a.md", "docs/b.md"]) == [
        "docs/b.md: not in the index"]


def own_headings(text):
    """The README's links to a heading of its own, by any path or address; an owner's name in another case is missed."""
    return [target for target in targets(text) if "#" in target and (
        resolve("README.md", target) == ROOT / "README.md"
        or re.match(re.escape(OWN[:-1]) + r"/?(?:\?[^#]*)?#", target))]


@pytest.mark.parametrize("link", [
    "#quick-start", "README.md#quick-start", "./README.md#quick-start", f"{OWN}blob/main/README.md#quick-start",
    f"{OWN}#quick-start", f"{OWN[:-1]}#quick-start", f"{OWN[:-1]}?tab=readme-ov-file#quick-start"])
def test_the_readme_links_no_heading_of_its_own(link):
    # A heading's anchor follows its words, and so differs in each translation of the README.
    assert own_headings(read("README.md")) == []
    assert own_headings(f"[q]({link}), [a](AGENTS.md#principles) and [r](README.md)") == [link]


def test_the_index_links_each_page_of_docs_once():
    assert "docs/example.md" in DOCS and "docs/commands.md" in DOCS, "docs/ lacks the example or the commands"
    # Each page of `docs/` is a door: its links, its TOML and its lack of a `console` are checked as the README's.
    assert set(DOCS) <= set(DOORS)
    assert index(read("README.md"), DOCS) == []


def test_the_index_check_finds_a_page_it_misses():
    text = ("## Contents\n\n- [A](docs/a.md)\n- [B](docs/deeper/b.md)\n- [A again](./docs/a.md)\n- [Out](../out.md)\n\n"
            "## Quick start\n\n[C](docs/c.md)\n")
    pages = ["docs/a.md", "docs/c.md", "docs/deeper/b.md", "docs/deeper/orphan.md"]
    assert index(text, pages) == ["docs/c.md: not in the index", "docs/deeper/orphan.md: not in the index",
                                  "docs/a.md: linked 2 times"]


def found(pattern, text, what):
    match = re.search(pattern, text, re.S)
    assert match, what
    return match[0] if match.lastindex is None else match[1]


def test_the_readme_opens_with_the_logo_for_each_theme_and_the_badge():
    block = found(r'\A<p align="center">.*?</p>', read("README.md"), "the README opens with no centered block")
    # A blank line ends an HTML block, and what came after it would be drawn as Markdown.
    assert "\n\n" not in block
    dark = found(r'<source media="\(prefers-color-scheme: dark\)" srcset="([^"]+)"', block, "no dark logo")
    light = found(rf'<img src="([^"]+)" alt="{re.escape(ALT)}"', block, "no light logo with the author's alt text")
    assert [light, dark] == LOGO
    assert f'{OWN}actions/workflows/ci.yml/badge.svg' in block


def still(text):
    """Whether an SVG draws only what it holds: no script or handler, and nothing it fetches, by a link, an image, an
    embedded page or a style's `@import` or `url()`."""
    return not re.search(r"<script|<style|<foreignObject|<image|\son\w+\s*=|href|url\(", text, re.I)


@pytest.mark.parametrize("name", LOGO)
def test_the_logo_is_a_still_svg_of_its_own(name):
    text = read(name)
    assert ET.fromstring(text).tag == "{http://www.w3.org/2000/svg}svg"
    assert still(text)
    assert read(LOGO[0]) != read(LOGO[1])


@pytest.mark.parametrize("planted", ['<style>@import url("https://example.invalid/a.css");</style>',
                                     '<script>alert(1)</script>', '<rect onload="alert(1)"/>',
                                     '<image href="https://example.invalid/a.png"/>',
                                     '<rect fill="url(https://example.invalid/p.svg#g)"/>',
                                     '<rect style="fill:url(https://example.invalid/p.svg#g)"/>'])
def test_an_svg_that_runs_or_fetches_is_not_still(planted):
    assert not still(read(LOGO[0]).replace("</svg>", f"{planted}</svg>"))


def blocks(text):
    """Each code block of a page that names a language, as the pinned renderer draws it from Markdown of any form."""
    return [(info.lower(), html.unescape(body)) for info, body in re.findall(
        r'<pre><code class="language-([^"]+)">(.*?)</code></pre>', render.draw(text), re.S)]


def transcript(text):
    """The commands of a page's `console` blocks, each with what it printed."""
    steps = []
    for info, body in blocks(text):
        for line in body.splitlines() if info in ("console", "shell-session", "shellsession", "sh-session") else ():
            if line.startswith("$ "):
                steps.append((shlex.split(line[2:]), []))
            else:
                steps[-1][1].append(line)
    return [(command, "\n".join(lines) + "\n") for command, lines in steps]


def test_what_the_readme_shows_the_example_print_is_what_the_tool_prints(project, capsys):
    shown = transcript(read("README.md"))
    assert [command for command, _ in shown] == [["aidd-notch", "--root", SHELF, "status"]]
    for command, printed in shown:
        assert run(project, capsys, *command[3:]) == (0, printed)


def consoles(names, page=read):
    """The pages, of those named, that show a `console` block, but the READMEs: a translation's is the English's."""
    return [name for name in names if not name.startswith("README") and transcript(page(name))]


def test_only_the_readme_shows_what_the_tool_prints():
    # Only the README's `console` is held to what the tool prints; one elsewhere would go stale unseen.
    assert consoles(DOORS) == []
    planted = "Run it:\n\n```console\n$ aidd-notch status\nDone: B1\n```\n"
    assert consoles(DOORS, lambda name: planted) == [door for door in DOORS if not door.startswith("README")]


def held(body):
    """Whether a TOML block is whole lines, in a row, of the example file its first line names."""
    first, _, rest = body.partition("\n")
    name = found(r"\A# (examples/(?:[\w-]+/)+[\w-]+\.toml)\Z", first, f"no file of examples/ named first: {first}")
    return f"\n{rest}" in f"\n{read(name)}"


def tomls(name, text=None):
    return [body for info, body in blocks(read(name) if text is None else text) if info == "toml"]


@pytest.mark.parametrize("form, name", [
    ("```{}\n{}\n```", "shellsession"), ("~~~{}\n{}\n~~~", "sh-session"), ("```{}\n{}\n````", "Console"),
    ("- Run it:\n\n  ```{}\n  {}\n  ```", "shell-session"), ("> ```{}\n> {}\n> ```", "console")])
def test_a_code_block_of_any_form_and_name_is_seen(form, name):
    assert tomls("", form.format("TOML", "# x")) == ["# x\n"]
    assert transcript(form.format(name, "$ aidd-notch status")) == [(["aidd-notch", "status"], "\n")]


def test_each_toml_a_door_shows_is_in_the_example_file_it_names():
    assert tomls("docs/example.md"), "docs/example.md shows no TOML of the example"
    assert [(name, body) for name in DOORS for body in tomls(name) if not held(body)] == []


@pytest.mark.parametrize("first", ["# roadmap/project.toml", "# examples/../roadmap/project.toml"])
def test_a_toml_block_of_a_file_outside_the_examples_is_not_held(first):
    with pytest.raises(AssertionError, match="no file of examples/"):
        held(f"{first}\n[[item]]")


def test_a_toml_block_cut_inside_a_line_is_not_held():
    # A block cut inside a line shows a line the file does not have.
    first, _, rest = tomls("docs/example.md")[0].partition("\n")
    assert held(f"{first}\n{rest}") and not held(f"{first}\n{rest[1:]}")


def test_the_commands_table_lists_the_commands_there_are(capsys):
    table = read("docs/commands.md")
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    listed = set(re.findall(r"^\| `(\w+)", table, re.M))
    assert listed == set(re.search(r"\{([a-z,]+)\}", capsys.readouterr().out)[1].split(","))


def test_gitattributes_marks_the_pages_as_generated_and_keeps_the_readmes_in_lf():
    # Each attribute reaches every clone: the READMEs stay in LF, the blob their translations name; any other `text`,
    # `eol` or `filter` would change the bytes a checkout writes, and so what a closing compares with `HEAD`.
    assert read(".gitattributes") == "/pages/** linguist-generated=true\n/README*.md text eol=lf\n"
