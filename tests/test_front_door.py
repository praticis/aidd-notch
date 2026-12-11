"""The repository's front door: what the README and the files beside it point at exists, and what the README shows of
the example is what the example holds and what the tool prints."""
import re
import shlex
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest
from conftest import run

from aidd_notch import cli

ROOT = Path(__file__).resolve().parents[1]
# The pages a reader opens from the repository's root, whose relative links resolve against the tree.
DOORS = ["README.md", "CONTRIBUTING.md", "SECURITY.md"]
# GitHub draws these from the page of a new issue or pull request, where a relative link would not reach the tree.
FORMS = [".github/ISSUE_TEMPLATE/config.yml", ".github/ISSUE_TEMPLATE/defect.yml",
         ".github/ISSUE_TEMPLATE/capability.yml", ".github/pull_request_template.md"]
LOGO = [".github/assets/logo/signature-light.svg", ".github/assets/logo/signature-dark.svg"]
ALT = "aidd-notch logo: a woodpecker head with a notched red crest and a red beak"
OWN = "https://github.com/praticis/aidd-notch/"
FENCE = re.compile(r"^(`{3,})(\w*)[^\n]*\n(.*?)^\1[ \t]*$", re.S | re.M)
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
    return (ROOT / name).parent / path if path else ROOT / name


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


@pytest.mark.parametrize("name", DOORS)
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
])
def test_the_link_check_finds_what_a_link_misses(name, text, lost):
    assert [line.rpartition(": ")[2] for line in broken(name, name == "README.md", text)] == [lost]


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


@pytest.mark.parametrize("name", [*DOORS, *FORMS, ".gitattributes"])
def test_nothing_public_names_the_private_folder_or_a_machine(name):
    assert not re.search(r"\.local\b|/Users/|/home/", read(name))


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


def transcript(text):
    """The commands of the README's `console` blocks, each with what it printed."""
    steps = []
    for _, info, body in FENCE.findall(text):
        for line in body.splitlines() if info == "console" else ():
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


def held(body):
    """Whether a TOML block is whole lines, in a row, of the example file its first line names."""
    first, _, rest = body.partition("\n")
    name = found(rf"\A# ({re.escape(SHELF)}/[\w./-]+\.toml)\Z", first, f"no file named first: {first}")
    return f"\n{rest}" in f"\n{read(name)}"


def tomls():
    return [body for _, info, body in FENCE.findall(read("README.md")) if info == "toml"]


def test_each_toml_the_readme_shows_is_in_the_example_file_it_names():
    assert tomls(), "the README shows no TOML of the example"
    assert [body for body in tomls() if not held(body)] == []


def test_a_toml_block_cut_inside_a_line_is_not_held():
    # A block cut inside a line shows a line the file does not have.
    first, _, rest = tomls()[0].partition("\n")
    assert held(f"{first}\n{rest}") and not held(f"{first}\n{rest[1:]}")


def test_the_commands_table_lists_the_commands_there_are(capsys):
    table = read("README.md").split("\n## Try it\n")[1].split("\n## ")[0]
    with pytest.raises(SystemExit):
        cli.main(["--help"])
    listed = set(re.findall(r"^\| `(\w+)", table, re.M))
    assert listed == set(re.search(r"\{([a-z,]+)\}", capsys.readouterr().out)[1].split(","))


def test_gitattributes_marks_only_this_projects_pages_as_generated():
    # Any other attribute would reach every clone: `text`, `eol` or a `filter` change the bytes a checkout writes, and so
    # what a closing compares with `HEAD`.
    assert read(".gitattributes") == "/pages/** linguist-generated=true\n"
