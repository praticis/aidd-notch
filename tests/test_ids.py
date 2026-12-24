"""The form of an id, one for every project: the ids it takes, whole on the pages, and the pages `render` deletes by it."""
import re

import pytest
from conftest import put, run, swap

from aidd_notch import paths
from aidd_notch.model import FORMS

TAKEN = ["B1", "F1.29", "C-1", "E4-2", "E4-2-3", "PROJ-123", "FE-UI-3", "RFC-0012", "FE_1", "E4_2-3.1", "COM10", "COM1_2",
         "CONS1"]
REFUSED = ["c-1", "API", "C-", "C--1", "C-1-", "_1", "FE__1", "FE_1_", "1C", "É1", "C-١", "COM1", "LPT9.2", "CON.1", "NUL.1-3",
           "PRN.1", "AUX.2"]


def renamed(root, name):
    """The example, its item B1 and what is of it under another id."""
    for path in [*sorted((root / "roadmap").glob("*.toml")), *sorted((root / "cards").glob("*.toml"))]:
        path.write_text(re.sub(r'"B1"', f'"{name}"', path.read_text(encoding="utf-8")), encoding="utf-8", newline="\n")
    for folder in ("cards", "state"):
        (root / folder / "B1.toml").rename(root / folder / f"{name}.toml")


@pytest.mark.parametrize("name", TAKEN)
def test_an_id_takes_each_separator(project, capsys, name):
    """Each page shows the id whole, and a command takes it: its card, its state and its page are named by it."""
    renamed(project, name)
    # The id is part of what the marks of the item, and of those that depend on it, are made from.
    marks = dict(re.findall(r"^(\S+) @ ([0-9a-f]{8})", run(project, capsys, "marks")[1], re.MULTILINE))
    for path in sorted((project / "cards").glob("*.toml")):
        put(project, f"cards/{path.name}", re.sub(r'item_mark = "[0-9a-f]{8}"', f'item_mark = "{marks[path.stem]}"',
                                                  path.read_text(encoding="utf-8")))
    assert run(project, capsys, "close", name, "--again")[0] == 0
    code, out = run(project, capsys, "check")
    assert code == 0 and out.endswith("No finding.\n"), out
    assert f"- [x] {name} " in (project / "pages" / "roadmap" / "base.md").read_text(encoding="utf-8")
    assert f"# Execution card: {name} · " in (project / "pages" / "cards" / f"{name}.md").read_text(encoding="utf-8")
    assert f"Done: {name}\n" in run(project, capsys, "status")[1]


@pytest.mark.parametrize("name", REFUSED)
def test_an_id_out_of_the_form_is_refused(project, capsys, name):
    swap(project, "roadmap/base.toml", 'id = "B5"', f'id = "{name}"')
    code, out = run(project, capsys, "check")
    assert code == 1 and f"`id` does not have the form of id: {name!r}" in out, out


def test_the_pages_form_is_the_ids_form(project, capsys):
    """`render` deletes a page of a card that left, of any id, and what a write of it left; a file that no id names stays."""
    assert paths.FORMS["cards"] == FORMS["id"] + r"\.md"
    gone = [f"{name}.md" for name in ("C-1", "E4-2-3", "FE_1", "B77", "adr-0001")] + ["C-1.md.partial"]
    kept = ["README.md", "C-.md", "COM1.md", "notes-1a.md", "C-1.txt"]
    for name in gone + kept:
        put(project, f"pages/cards/{name}", "left here\n")
    code, out = run(project, capsys, "check")
    assert code == 1 and all(f"pages/cards/{name}: " in out for name in kept + gone)
    assert run(project, capsys, "render")[0] == 0
    assert [name for name in gone + kept if (project / "pages" / "cards" / name).exists()] == kept


def test_a_page_s_name_is_in_ascii_in_any_case(project, capsys):
    """A page made by hand stays, though a letter of its name is another case of an ASCII one for Python: the dotless i,
    the long s and the sign for kelvin."""
    gone = ["cards/b77.md", "cards/ADR-1.MD", "roadmap/old.md", "roadmap/OLD-2.md"]
    kept = ["cards/kas\u0131m-2026.md", "cards/\u017f1.md", "cards/\u212a1.md", "roadmap/\u017fpec.md", "STAND\u0131NG.md"]
    for name in gone + kept:
        put(project, f"pages/{name}", "by hand\n")
    assert run(project, capsys, "render")[0] == 0
    assert [name for name in gone + kept if (project / "pages" / name).exists()] == kept
    assert run(project, capsys, "check")[0] == 1
