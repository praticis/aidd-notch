"""A project's labels: drawn as the generator's text, in a form that a sweep of every place they take proves cannot
change a page; English keeps its bytes; a label missing in another language is a finding, and drawn in English."""
import re
import shutil
import subprocess
import sys
import unicodedata

import pytest
from conftest import EXAMPLE, prove, put
from sweep import CANDIDATES, MARKS, places, sweep

from aidd_notch import cli, ops, page_check, pages
from aidd_notch.labels import ASCII_MARKS, IGNORABLE, LABELS, SLOTS, refused
from aidd_notch.model import FORMS
from aidd_notch.page_check import alone, check_page
from aidd_notch.pages import V, build
from aidd_notch.store import Roadmap

CHECKOUT = EXAMPLE.parents[1]
SECOND = CHECKOUT / "examples" / "estante"


def sentinels(tag: str) -> dict:
    """A label for each key, of the form, that no other contains: the tag, the key's letters, the tag, its slots."""
    return {key: f"{tag}{key.replace('_', '')}{tag}" + "".join(f" {{{slot}}}" for slot in SLOTS[key]) for key in LABELS}


def given(root, labels: dict, language: str = "en") -> None:
    put(root, "notch.toml", f'language = "{language}"\n\n[labels]\n' + "".join(f'{k} = "{v}"\n' for k, v in labels.items()))


def run(root, *args) -> int:
    return cli.entry(["--root", str(root), *args])


def pages_of(root) -> dict:
    return {p.relative_to(root).as_posix(): p.read_text(encoding="utf-8") for p in sorted((root / "pages").rglob("*.md"))}


def scenarios(tmp_path) -> list:
    """The example, and copies of it that draw what it does not: a tick found ready, an open card with every step done,
    an item ready without a card, the lists left empty, and items ready with a card and without, in both orders, one of
    them in a slice."""
    def found_ready(root):
        prove(root, "B3", 1)
        run(root, "step", "B3", "1", "--by", "agent", "--found-ready")

    def every_step_done(root):
        prove(root, "B2", 3, 4)
        run(root, "step", "B2", "3", "--by", "agent")
        run(root, "step", "B2", "4", "--by", "agent")
    def with_and_without(root):
        (root / "state" / "B2.toml").unlink()
        put(root, "notch.toml", 'slices = ["desk"]\n')
        with (root / "roadmap" / "base.toml").open("a", encoding="utf-8") as file:
            file.writelines(f'\n[[item]]\nid = "{name}"\ntitle = "{name}"\ndone_when = ["{name}"]\nverified_by = "anyone"\n'
                            f'depends_on = ["B1"]\n' for name in ("B6", "B7", "B8"))
            file.write('slice = "desk"\n')
        card = (root / "cards" / "B3.toml").read_text(encoding="utf-8")
        put(root, "cards/B8.toml", card.replace('item = "B3"', 'item = "B8"'))
    setups = {"the shelf": lambda root: None, "found ready": found_ready, "every step done": every_step_done,
              "ready without a card": lambda root: (root / "cards" / "B3.toml").unlink(),
              "empty lists": lambda root: (root / "state" / "B2.toml").unlink(),
              "ready with and without cards": with_and_without}
    out = []
    for name, setup in setups.items():
        root = shutil.copytree(EXAMPLE, tmp_path / name)
        setup(root)
        out.append(root)
    return out


def second(tmp_path) -> list:
    """The second example, and a copy of it with its lists left empty, which draws the label of none."""
    roots = [shutil.copytree(SECOND, tmp_path / "the second example"),
             shutil.copytree(SECOND, tmp_path / "its empty lists")]
    for name in ("B2", "B3"):
        (roots[1] / "estado" / f"{name}.toml").unlink()
    run(roots[1], "render")
    return roots


def test_a_scenario_draws_the_ready_with_and_without_cards_in_both_orders(tmp_path, capsys):
    """Each label beside itself and beside the other, in each order: with, with, without, without, with."""
    root = next(root for root in scenarios(tmp_path) if root.name == "ready with and without cards")
    assert run(root, "render") == 0
    capsys.readouterr()
    assert "- **Can start:** B2 (with a card), B3 (with a card), B6 (without a card), B7 (without a card), B8 (with a " \
           "card)\n" in (root / "pages" / "STANDING.md").read_text(encoding="utf-8")


def test_every_label_is_drawn_by_a_scenario(tmp_path, capsys):
    drawn = set()
    for root in scenarios(tmp_path):
        given(root, sentinels("Zq"))
        assert run(root, "render") == 0
        text = "".join(pages_of(root).values())
        drawn |= {key for key in LABELS if f"Zq{key.replace('_', '')}Zq" in text}
    capsys.readouterr()
    assert sorted(set(LABELS) - drawn) == []


def test_only_the_labels_change(tmp_path, capsys):
    seen = {}
    for tag in ("Za", "Zb"):
        root = shutil.copytree(EXAMPLE, tmp_path / tag)
        given(root, sentinels(tag))
        assert run(root, "render") == 0 and run(root, "check") == 0
        seen[tag] = pages_of(root)
    capsys.readouterr()
    for path, text in seen["Za"].items():
        for key in LABELS:
            letters = key.replace("_", "")
            text = text.replace(f"Za{letters}Za", f"Zb{letters}Zb")
        assert text == seen["Zb"][path], path


@pytest.mark.parametrize("source", ["the example", "this roadmap"])
def test_the_default_labels_given_change_nothing(tmp_path, capsys, source):
    origin = EXAMPLE if source == "the example" else CHECKOUT
    root = shutil.copytree(origin, tmp_path / "root", ignore=shutil.ignore_patterns(".git", ".local", "*.pyc"))
    before = pages_of(root)
    given(root, LABELS)
    assert run(root, "render") == 0 and run(root, "check") == 0
    capsys.readouterr()
    assert pages_of(root) == before


def test_a_missing_label_is_a_finding_drawn_in_english(project, capsys):
    labels = sentinels("Zq")
    del labels["can_start"]
    given(project, labels, "es")
    prove(project, "B3", 1)
    found = ops.check(project)[1]
    assert [(f.code, f.place) for f in found if f.code != "page-stale"] == [("label-missing", {"label": "can_start"})]
    assert run(project, "render") == 0 and "can start" in (project / "pages" / "roadmap" / "base.md").read_text()
    assert run(project, "step", "B3", "1", "--by", "agent") == 0 and run(project, "close", "B1", "--again") == 0
    capsys.readouterr()


def test_a_slot_holds_counts_dates_and_ids(tmp_path, capsys, monkeypatch):
    """A slot is filled, in each scenario and in the second example, with a count, a date, or ids joined by the
    generator's own separators: never empty, and never a text a person wrote."""
    fills, made = [], pages.label

    def label(rm, key, **slots):
        fills.extend(str(value) for value in slots.values())
        return made(rm, key, **slots)
    monkeypatch.setattr(pages, "label", label)
    for root in scenarios(tmp_path) + second(tmp_path):
        assert run(root, "render") == 0
    capsys.readouterr()
    ids = FORMS["id"]
    form = re.compile(rf"[0-9]+|[0-9]{{4}}-[0-9]{{2}}-[0-9]{{2}}|{ids}(, {ids})*")
    assert fills and [fill for fill in fills if not form.fullmatch(fill)] == []


@pytest.mark.parametrize("source", ["the example", "this roadmap", "the second example"])
def test_check_draws_each_page_twice_and_each_value_once(source, monkeypatch):
    root = {"the example": EXAMPLE, "this roadmap": CHECKOUT, "the second example": SECOND}[source]
    calls, real = [], page_check.draw
    monkeypatch.setattr(page_check, "draw", lambda text: (calls.append(text), real(text))[1])
    built = build(Roadmap(root))
    assert ops.check(root)[1] == []
    assert len(calls) == 2 * len(built) + sum(isinstance(part, V) for parts in built.values() for part in parts)


def test_labels_add_no_draw(project, capsys, monkeypatch):
    counts = []
    for labels in ({}, sentinels("Zq")):
        if labels:
            given(project, labels)
            assert run(project, "render") == 0
            capsys.readouterr()
        calls, real = [], page_check.draw
        monkeypatch.setattr(page_check, "draw", lambda text: (calls.append(text), real(text))[1])
        assert ops.check(project)[1] == []
        counts.append(len(calls))
        monkeypatch.setattr(page_check, "draw", real)
    assert counts[0] == counts[1]


def test_a_label_whose_filling_forms_a_token_draws_once_more(tmp_path, capsys, monkeypatch):
    """A label that, filled, holds the form of a value's token (`VALU{deps}ZZ`, with an item E1234) is no finding, and
    `check` draws once more than each page twice and each value once: the page's skeleton, drawn again with a prefix."""
    root = shutil.copytree(EXAMPLE, tmp_path / "shelf")
    for path in list(root.rglob("*.toml")):
        text = path.read_text(encoding="utf-8")
        path.write_text(re.sub(r"\bE1\b", "E1234", text), encoding="utf-8")
    given(root, {"waits_for": "VALU{deps}ZZ"})
    assert run(root, "render") == 0
    capsys.readouterr()
    assert "VALUE1234ZZ" in "".join(pages_of(root).values())
    calls, real = [], page_check.draw
    monkeypatch.setattr(page_check, "draw", lambda text: (calls.append(text), real(text))[1])
    built = build(Roadmap(root))
    assert ops.check(root)[1] == []
    assert len(calls) == 2 * len(built) + sum(isinstance(part, V) for parts in built.values() for part in parts) + 1


BLOCKED = """import sys
class Blocked:
    def find_spec(self, name, path=None, target=None):
        if name.split(".")[0] == "cmarkgfm":
            raise ModuleNotFoundError(name)
sys.meta_path.insert(0, Blocked())
from aidd_notch import cli
sys.exit(cli.entry(sys.argv[1:]))
"""


@pytest.mark.parametrize("labelled", [False, True])
def test_the_commands_but_check_need_no_renderer(project, labelled):
    """`status`, `render`, `step` and `close` run with no renderer to draw with, a project's labels given or not."""
    if labelled:
        given(project, sentinels("Zq"))
    prove(project, "B3", 1)
    for args in (("render",), ("status",), ("step", "B3", "1", "--by", "agent"), ("close", "B1", "--again")):
        done = subprocess.run([sys.executable, "-c", BLOCKED, "--root", str(project), *args], capture_output=True,
                              text=True)
        assert done.returncode == 0, (args, done.stderr)


def test_the_ignorable_table_holds_letters_and_marks():
    """The letters and marks of Unicode 15.0's `Default_Ignorable_Code_Point` (DerivedCoreProperties.txt), which Python
    does not give: a label of the form would hide them."""
    assert IGNORABLE == ((0x034F, 0x034F), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180D), (0x180F, 0x180F),
                         (0x3164, 0x3164), (0xFE00, 0xFE0F), (0xFFA0, 0xFFA0), (0xE0100, 0xE01EF))
    assert all(unicodedata.category(chr(n))[0] in "LM" for low, high in IGNORABLE for n in range(low, high + 1))


@pytest.mark.parametrize("source", ["the shelf", "found ready", "every step done", "ready without a card", "empty lists",
                                    "ready with and without cards", "the second example", "its empty lists"])
def test_a_label_of_the_form_changes_no_page(tmp_path, source):
    root = next(root for root in scenarios(tmp_path) + second(tmp_path) if root.name == source)
    calls, broken, cost = sweep(root)
    print(f"{source}: {cost}")
    assert calls > 1000 and broken == [], broken


def test_the_sweep_holds_each_class_the_form_takes():
    """Each class of character the form takes, but those `docs/notch-toml.md` calls best effort (the other letters
    and marks, and the punctuation that is not ASCII beyond the eight marks): a candidate of the sweep holds one of it."""
    held = set("".join(CANDIDATES))
    classes = {"a Latin letter": lambda c: c.isascii() and c.isalpha(),
               "a letter of another script": lambda c: not c.isascii() and unicodedata.category(c)[0] == "L",
               "a mark": lambda c: unicodedata.category(c)[0] == "M",
               "an ASCII digit": lambda c: c.isascii() and c.isdigit(),
               "a digit of another script": lambda c: not c.isascii() and unicodedata.category(c) == "Nd",
               "a space": lambda c: c == " ",
               **{f"the mark {mark}": (lambda c, mark=mark: c == mark) for mark in sorted(ASCII_MARKS | set(MARKS))}}
    assert [name for name, holds in classes.items() if not any(holds(c) for c in held)] == []


# Out of the form, each: a case that breaks a real place, or that a page draws as something else than its text.
PROBES = {"a character": ("can_start", "a*"), "a backslash": ("can_start", "a\\"), "brackets": ("can_start", "[a]"),
          "a hash": ("can_start", "a #"), "a comment": ("can_start", "<!-- a -->"), "a number and a dot": ("can_start", "1. a"),
          "a slot and a dot": ("items_done", "{n}. {done} a"), "emphasis": ("can_start", "*a*"),
          "code": ("can_start", "`a`"), "www": ("can_start", "a www")}


@pytest.mark.parametrize("key, text", PROBES.values(), ids=PROBES.keys())
def test_each_rule_of_the_form_has_a_case(key, text):
    assert refused(key, text) is not None
    filled = text.replace("{n}", "5").replace("{done}", "1")
    value = V(filled, "notch.toml", {"label": key})
    assert alone(value) != (filled, None) or any(check_page(path, [before, value, after])
                                                 for path, before, _, _, after, _, _ in places(EXAMPLE))


def test_the_second_example_draws_every_label_in_its_language(tmp_path, capsys, monkeypatch):
    """Each label is drawn, in the second example or in its copy of empty lists, and no English of the tool's own is
    left on its pages: what the skeleton holds beside the labels has no letter but in ids, paths, the names of files,
    marks, repositories, commits and commands in code, link targets and the `x` of a box ticked."""
    keys, made = set(), pages.label

    def label(rm, key, **slots):
        keys.add(key)
        return made(rm, key, **slots)
    monkeypatch.setattr(pages, "label", label)
    for root in second(tmp_path):
        assert ops.check(root)[1] == []
        for path, parts in build(Roadmap(root)).items():
            text = "".join(part for part in parts if isinstance(part, str) and not isinstance(part, pages.L))
            bare = re.sub(r"`[^`]*`|\]\([^)]*\)|\[x\]|STANDING\.md|" + FORMS["id"], "", text)
            assert not re.search(r"[^\W\d_]", bare), (path, bare)
    assert sorted(set(LABELS) - keys) == []
