"""What a value may hold: one line, no control or invisible character, a length, a ceiling per list, no empty list, and
nothing the page would hide. The data cases run through the command line on a copy of the example; the page cases put
one value of a page at a time in the place of another, straight through the generator and the page check."""
import copy
import functools
import unicodedata

import pytest
from conftest import EXAMPLE, run, swap

from aidd_notch import model
from aidd_notch.page_check import check_page
from aidd_notch.pages import V, build
from aidd_notch.store import Roadmap

B4_NOT_TO_DO = 'not_to_do = "compute a fine or warn of a late return: that is E3\'s"'
B4_DONE_WHEN = ('done_when = [\n  "a book that is on the shelf leaves with a registered reader, with the date it is due back",\n'
                '  "a book on loan does not leave again before it comes back",\n'
                '  "the return puts the book back on the shelf and closes the loan",\n]')
B3_EXECUTES = 'executes = "a strong model, with the author: the model asks and writes, the author answers"'
B3_DO_NOT = 'do_not = [\n  "Do not make up the rule of who may register: ask the author.",\n]'
B3_STOP_IF = 'stop_if = [\n  "the author cannot say which document the library accepts",\n]'
B3_LAST = 'proof_has = ["def test_"]'
E2_WHY = 'verified_why = "the tag is the author\'s"'


def refused(project, capsys, finding):
    code, out = run(project, capsys, "check")
    assert code == 1 and finding in out, out
    assert run(project, capsys, "render")[0] == 2


def accepted(project, capsys):
    assert run(project, capsys, "render")[0] == 0
    code, out = run(project, capsys, "check")
    assert code == 0 and "No finding." in out, out


def line(root, rel, start, new):
    """Puts `new` in place of the one line of a file that opens with `start`, whatever the rest of it holds."""
    path = root / rel
    lines = path.read_text(encoding="utf-8").split("\n")
    at = [k for k, one in enumerate(lines) if one.startswith(start)]
    assert len(at) == 1, (rel, start)
    lines[at[0]] = new
    path.write_text("\n".join(lines), encoding="utf-8", newline="\n")


def entries(key, n, one_per_line=False):
    """A list of `n` entries; a card's list is written one entry per line, as the tool writes a card."""
    if one_per_line:
        return f"{key} = [\n" + "".join(f'  "entry {k}",\n' for k in range(1, n + 1)) + "]"
    return f"{key} = [" + ", ".join(f'"entry {k}"' for k in range(1, n + 1)) + "]"


def steps(n):
    return B3_LAST + "".join(f'\n\n[[step]]\ndo = "Step {k}."\nproof = ["docs/readers.md"]' for k in range(4, n + 1))


TWO_LINES = [
    ("a done_when entry that opens with a link's definition", "roadmap/base.toml",
     '  "a book on loan does not leave again before it comes back",',
     r'  "[a]: <https://example.com> \"due date\"\na book on loan does not leave again before it comes back",',
     "roadmap/base.toml: B4: `done_when`, 2: holds more than one line"),
    ("the map's title", "roadmap/map.toml", 'title = "Shelf: roadmap"', r'title = "Shelf:\nroadmap"',
     "roadmap/map.toml: `title`: holds more than one line"),
    ("who executes a card", "cards/B3.toml", B3_EXECUTES, r'executes = "a strong model,\nwith the author"',
     "cards/B3.toml: `executes`: holds more than one line"),
    ("a proof term", "cards/B3.toml", 'proof_has = ["Accepted document"]', r'proof_has = ["Accepted\ndocument"]',
     "cards/B3.toml: step 1: `proof_has`, 1: holds more than one line"),
    ("who ticked a step", "state/B2.toml", 'by = "agent", mark = "c7149ee2"', r'by = "a\ngent", mark = "c7149ee2"',
     "state/B2.toml: done 1: `by`: holds more than one line"),
]


@pytest.mark.parametrize("rel, old, new, finding", [case[1:] for case in TWO_LINES], ids=[case[0] for case in TWO_LINES])
def test_a_text_of_two_lines_is_a_finding(project, capsys, rel, old, new, finding):
    swap(project, rel, old, new)
    refused(project, capsys, finding)


BREAKS = [r"\r", r" ", r" "]
UNSEEN = [(r"\t", "U+0009"), (r"\u007F", "U+007F"), (r"\u0085", "U+0085"), (r"­", "U+00AD"), (r"​", "U+200B"),
          (r"‮", "U+202E"), (r"﻿", "U+FEFF"), (r"\U000E0041", "U+E0041"), (r"\U00013439", "U+13439")]


@pytest.mark.parametrize("escape", BREAKS)
def test_a_line_break_of_any_kind_is_a_finding(project, capsys, escape):
    swap(project, "roadmap/base.toml", B4_NOT_TO_DO, B4_NOT_TO_DO.replace("fine or", f"fine{escape}or"))
    refused(project, capsys, "roadmap/base.toml: B4: `not_to_do`: holds more than one line")


@pytest.mark.parametrize("escape, point", UNSEEN, ids=[case[1] for case in UNSEEN])
def test_a_control_or_invisible_character_is_a_finding(project, capsys, escape, point):
    """U+13439 is a format character since Unicode 15.0, which Python 3.11 does not know: the rule is the same on every
    Python only if its table is fixed."""
    swap(project, "roadmap/base.toml", B4_NOT_TO_DO, B4_NOT_TO_DO.replace("fine or", f"fine{escape}or"))
    refused(project, capsys, f"roadmap/base.toml: B4: `not_to_do`: holds a control or invisible character ({point})")


def test_the_table_of_unseen_characters_is_unicode_15():
    """The table holds every character this Python puts in Cc, Cf, Zl or Zp, and on Unicode 15.0 nothing else: a later
    Unicode that adds one fails here, and the table is written again."""
    table = {point for start, end in model.UNSEEN for point in range(start, end + 1)}
    here = {point for point in range(0x110000) if unicodedata.category(chr(point)) in ("Cc", "Cf", "Zl", "Zp")}
    assert here <= table
    assert here == table or unicodedata.unidata_version != "15.0.0"


LENGTHS = [
    ("a title", "roadmap/base.toml", 'title = "Loan and return: a book leaves with a reader and comes back"', 'title = "{}"',
     "roadmap/base.toml: B4: `title`", 60),
    ("an item's text", "roadmap/base.toml", B4_NOT_TO_DO, 'not_to_do = "{}"', "roadmap/base.toml: B4: `not_to_do`", 160),
    ("a done_when entry", "roadmap/base.toml", '  "a book on loan does not leave again before it comes back",', '  "{}",',
     "roadmap/base.toml: B4: `done_when`, 2", 160),
    ("a card's text", "cards/B3.toml", B3_EXECUTES, 'executes = "{}"', "cards/B3.toml: `executes`", 160),
]


@pytest.mark.parametrize("over", [0, 1], ids=["at the limit", "one over"])
@pytest.mark.parametrize("rel, old, new, label, top", [case[1:] for case in LENGTHS], ids=[case[0] for case in LENGTHS])
def test_a_text_holds_at_most_its_length(project, capsys, rel, old, new, label, top, over):
    """Counted in code points: an "é" is one, though UTF-8 writes it in two bytes."""
    swap(project, rel, old, new.format("é" * (top + over)))
    if over:
        refused(project, capsys, f"{label}: holds {top + 1} characters, over {top}")
    else:
        accepted(project, capsys)


CEILINGS = [
    ("done_when", lambda r, n: swap(r, "roadmap/base.toml", B4_DONE_WHEN, entries("done_when", n)),
     "roadmap/base.toml: B4: `done_when`", 6),
    ("sketch", lambda r, n: line(r, "roadmap/base.toml", "sketch = ", entries("sketch", n)),
     "roadmap/base.toml: B5: `sketch`", 6),
    ("step", lambda r, n: swap(r, "cards/B3.toml", B3_LAST, steps(n)), "cards/B3.toml: `step`", 12),
    ("do_not", lambda r, n: swap(r, "cards/B3.toml", B3_DO_NOT, entries("do_not", n, True)), "cards/B3.toml: `do_not`", 5),
    ("stop_if", lambda r, n: swap(r, "cards/B3.toml", B3_STOP_IF, entries("stop_if", n, True)),
     "cards/B3.toml: `stop_if`", 5),
]


@pytest.mark.parametrize("over", [0, 1], ids=["at the ceiling", "one over"])
@pytest.mark.parametrize("edit, label, top", [case[1:] for case in CEILINGS], ids=[case[0] for case in CEILINGS])
def test_a_list_holds_at_most_its_ceiling(project, capsys, edit, label, top, over):
    edit(project, top + over)
    if over:
        refused(project, capsys, f"{label}: holds {top + 1} entries, over {top}")
    else:
        accepted(project, capsys)


EMPTY = [
    ("done_when", lambda r: swap(r, "roadmap/base.toml", B4_DONE_WHEN, "done_when = []"),
     "roadmap/base.toml: B4: `done_when` is empty"),
    ("sketch", lambda r: line(r, "roadmap/base.toml", "sketch = ", "sketch = []"), "roadmap/base.toml: B5: `sketch` is empty"),
    ("step", lambda r: (r / "cards" / "B4.toml").write_text(
        'item = "B4"\nitem_mark = "00000000"\nexecutes = "anyone"\nrepos = ["shelf"]\nordered = true\nstep = []\n',
        encoding="utf-8"), "cards/B4.toml: `step` is empty"),
    ("proof", lambda r: swap(r, "cards/B3.toml", 'proof = ["docs/readers.md"]', "proof = []"),
     "cards/B3.toml: step 1: `proof` is empty"),
]


@pytest.mark.parametrize("edit, finding", [case[1:] for case in EMPTY], ids=[case[0] for case in EMPTY])
def test_an_empty_list_is_a_finding(project, capsys, edit, finding):
    """An empty `proof` would let a step be ticked with nothing proved."""
    edit(project)
    refused(project, capsys, finding)


KINDS = [
    ("a sketch of one text", lambda r: line(r, "roadmap/base.toml", "sketch = ", 'sketch = "one text"'),
     "roadmap/base.toml: B5: `sketch` is not of the expected kind (strs)"),
    ("a note of two lines", lambda r: swap(r, "roadmap/delivery.toml", E2_WHY, E2_WHY + "\n" + r'note = "first\nsecond"'),
     "roadmap/delivery.toml: E2: `note`: holds more than one line"),
    ("a note as a list", lambda r: swap(r, "roadmap/delivery.toml", E2_WHY, E2_WHY + '\nnote = ["first", "second"]'),
     "roadmap/delivery.toml: E2: `note` is not of the expected kind (str)"),
]


@pytest.mark.parametrize("edit, finding", [case[1:] for case in KINDS], ids=[case[0] for case in KINDS])
def test_a_sketch_is_a_list_and_a_note_one_line(project, capsys, edit, finding):
    edit(project)
    refused(project, capsys, finding)


def test_a_note_and_a_sketch_on_the_family_page(project, capsys):
    line(project, "roadmap/base.toml", "sketch = ", 'sketch = ["it is not decided whether the search forgives a typing '
         'mistake", "nor what measures that it found the right book"]')
    swap(project, "roadmap/delivery.toml", E2_WHY, E2_WHY + "\nnote = \"the tag waits for the author's signature\"")
    accepted(project, capsys)
    base = (project / "pages" / "roadmap" / "base.md").read_text(encoding="utf-8")
    assert ("  - **Sketch:**\n    - it is not decided whether the search forgives a typing mistake\n"
            "    - nor what measures that it found the right book\n  - **First step:**") in base
    delivery = (project / "pages" / "roadmap" / "delivery.md").read_text(encoding="utf-8")
    assert "  - **Note:** the tag waits for the author's signature\n  - **State:**" in delivery


HIDES = {
    "a link's definition": '[a]: <https://example.com> "due date"',
    "a whole comment": "<!-- due date -->",
    "a comment in the middle": "due <!-- date --> words",
    "raw HTML": "due <b>date</b> words",
    "struck text": "~~due date~~ words",
    "an image": "![due date](https://example.com/p.png)",
    "an image in the middle": "see ![due date](https://example.com/p.png) here",
    "a link's title": '[due](https://example.com "date words")',
    "a footnote": "[^1]: due date words",
    "a link with no text": "[](https://example.com)",
    "a link of a space": "[ ](https://example.com)",
    "a link with no text in the middle": "see [](https://example.com) here",
    "a reference that draws a blank": "&nbsp;",
    "a reference of zero width": "due&#8203;date",
    "a reference that turns the text": "due &#x202E;date words",
    "a reference of a soft hyphen": "due&shy;date",
    "a reference of a paragraph separator": "due&#x2029;date",
    "a reference of a line feed": "due date&#10;",
}
SHOWS = {"references to ordinary characters": "R&amp;D, and a&nbsp;b", "emphasis": "due *date* words",
         "a reference in code": "`&#8203;` in code"}
TERMS = {"a backtick": ("a`b", True), "a term in backticks": ("`note`", True), "a backtick inside": ("def `test_`", True),
         "spaces at the ends": (" x ", True), "a backtick at the end": ("x`", True), "two backticks inside": ("a``b", False)}


@functools.cache
def values() -> tuple:
    """Every value of every page of the example: its page, the page's parts and where it stands in them."""
    return tuple((path, parts, k) for path, parts in build(Roadmap(EXAMPLE)).items()
                 for k, part in enumerate(parts) if isinstance(part, V))


def is_term(value) -> bool:
    return value.place.get("key") == "proof_has"


def where(value) -> tuple:
    """A value as a finding names it: its file and its place."""
    return value.file, value.place


def drawn(path, parts, k, text):
    """The findings of a page with the value at `k` holding `text` in place of what it holds."""
    value = copy.copy(parts[k])
    value.text = text
    return check_page(path, parts[:k] + [value] + parts[k + 1:])


def named(path, parts, k, text) -> bool:
    return any(finding.place == {"source": parts[k].file, **parts[k].place} for finding in drawn(path, parts, k, text))


def test_the_sweep_reaches_every_value():
    texts = [one for one in values() if not is_term(one[1][one[2]])]
    assert len(texts) > 70 and len(values()) - len(texts) == 10


@pytest.mark.parametrize("text", HIDES.values(), ids=HIDES.keys())
def test_every_value_of_every_page(text):
    """Each value of each page, one at a time, holding what the page would hide or show as something else."""
    missed = [where(parts[k]) for path, parts, k in values() if not is_term(parts[k]) and not named(path, parts, k, text)]
    assert not missed


@pytest.mark.parametrize("text", SHOWS.values(), ids=SHOWS.keys())
def test_an_ordinary_value_passes_on_every_page(text):
    wrong = [where(parts[k]) for path, parts, k in values() if not is_term(parts[k]) and drawn(path, parts, k, text)]
    assert not wrong


@pytest.mark.parametrize("text", HIDES.values(), ids=HIDES.keys())
def test_a_proof_term_shows_as_written_what_a_value_would_hide(text):
    """A term is drawn as code, where Markdown is not read: what a value may not hold, a term shows as it is."""
    wrong = [where(parts[k]) for path, parts, k in values() if is_term(parts[k]) and drawn(path, parts, k, text)]
    assert not wrong


@pytest.mark.parametrize("text, deformed", TERMS.values(), ids=TERMS.keys())
def test_a_proof_term_is_drawn_as_code_that_holds_it(text, deformed):
    """The page must show the term the proof looks for, character for character."""
    wrong = [where(parts[k]) for path, parts, k in values() if is_term(parts[k]) and named(path, parts, k, text) != deformed]
    assert not wrong
