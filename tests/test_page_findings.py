"""A page's finding: the place it names and its neighbour, and what is no cause for one."""
import pytest
from conftest import ask, swap
from planted import NAMED

from aidd_notch import ops, page_check
from aidd_notch.pages import V


@pytest.mark.parametrize("edits, page, place, other", [case[1:] for case in NAMED], ids=[case[0] for case in NAMED])
def test_a_page_finding_names_a_place_and_its_neighbour(project, capsys, edits, page, place, other):
    """The value of the piece that first differs, the one before when the piece is the skeleton's, and the neighbour on
    the other side of that piece; the one that breaks the page is one of the two, or, with a delimiter dormant in
    another value, a third."""
    for rel, old, new in edits:
        swap(project, rel, old, new)
    assert ask(project, capsys, "render")[0] == 0
    found = ops.check(project)[1]
    assert [(f.code, f.file, f.place, f.params) for f in found] == [("value-changes-around", page, place, {"other": other})]


def test_an_empty_id_is_said_as_before(project, capsys):
    """An item whose `id` is empty is said at its place, which is empty: the file, then nothing, then the key."""
    swap(project, "roadmap/base.toml", 'id = "B4"', 'id = ""')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "- roadmap/base.toml: : `id` is empty" in out.splitlines(), out


def test_a_token_shaped_datum_breaks_no_page(project, capsys, monkeypatch):
    swap(project, "cards/B3.toml", 'proof = ["docs/readers.md"]', 'proof = ["VALUE0000ZZ"]')
    assert ask(project, capsys, "render")[0] == 0
    assert ops.check(project)[1] == []
    two = ["# Title\n\nVerified by VALUE0000ZZ VALUEQ0000ZZ (", V("alpha", "x.toml", {"key": "a"}), ")\n"]
    assert page_check.check_page("p.md", two) == []
    many = ["# Title\n\n"] + [part for n in range(10001) for part in ("- ", V("alpha", "x.toml", {"key": "a"}), "\n")]
    calls, real = [], page_check.draw
    monkeypatch.setattr(page_check, "draw", lambda text: (calls.append(1), real(text))[1])
    assert page_check.check_page("p.md", many) == []
    # Each value once, the skeleton and the page once: a token of five digits is a token, not a cause to draw again.
    assert len(calls) == 10001 + 2
