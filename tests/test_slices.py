"""An item's slice: one of a list the project closes in its `notch.toml`, shown on the page as written, and part of no
mark, so that a slice given, changed or taken out makes no card stale and no closing one of another item."""
import re

import pytest
from conftest import ask, put, swap, written

from aidd_notch import ops

B1_DEPENDS = '''verified_by = "anyone"
depends_on = []
'''


def sliced(root, name, *listed):
    """The example with B1, whose card is closed, in a slice, and with the slices given in its `notch.toml`."""
    if listed:
        put(root, "notch.toml", f"slices = [{', '.join(repr(one) for one in listed)}]\n".replace("'", '"'))
    swap(root, "roadmap/base.toml", B1_DEPENDS, f'{B1_DEPENDS}slice = "{name}"\n')


def test_a_slice_changes_no_mark(project, capsys):
    """Each item's mark is the same with no slice, with one and with another, and the closed item is not one that
    changed: only its page is written again."""
    before = ask(project, capsys, "marks")
    sliced(project, "desk", "desk", "site")
    assert ask(project, capsys, "marks") == before
    assert [(f.code, f.file) for f in ops.check(project)[1]] == [("page-stale", "pages/roadmap/base.md")]
    swap(project, "roadmap/base.toml", 'slice = "desk"', 'slice = "site"')
    assert ask(project, capsys, "marks") == before
    swap(project, "roadmap/base.toml", 'slice = "site"\n', "")
    assert ask(project, capsys, "marks") == before and ops.check(project)[1] == []


@pytest.mark.parametrize("name", ["desk", "préstamos", "a._b_", "www.a.b", "1-2"])
def test_the_page_shows_the_slice_as_written(project, capsys, name):
    sliced(project, name, "other", name)
    assert ask(project, capsys, "render")[0] == 0 and ops.check(project)[1] == []
    assert f"  - **Slice:** `{name}`\n  - **State:** done on " in (project / "pages" / "roadmap" / "base.md").read_text(encoding="utf-8")


@pytest.mark.parametrize("listed", [(), ("site",), ("Desk",)], ids=["no list", "another", "another case"])
def test_a_slice_is_one_the_project_lists(project, capsys, listed):
    """A slice out of the list, or with no list, is a finding that stops neither the pages nor a tick of another item."""
    sliced(project, "desk", *listed)
    assert ask(project, capsys, "render")[0] == 0
    code, out = ask(project, capsys, "check")
    assert code == 1 and "1 finding(s):" in out, out
    assert "- roadmap/base.toml: B1: the slice desk is not one of the `slices` of `notch.toml`" in out


@pytest.mark.parametrize("listed, item, said", [
    ('["a b"]', "x", "notch.toml: `slices` does not have the form of name: 'a b'"),
    ('"desk"', "x", "notch.toml: `slices` is not of the expected kind (strs)"),
    ('["desk"]', "a b", "roadmap/base.toml: B1: `slice` does not have the form of name: 'a b'"),
    ('["desk"]', "", "roadmap/base.toml: B1: `slice` is empty")])
def test_a_slice_out_of_form_stops_the_pages(project, capsys, listed, item, said):
    sliced(project, item)
    put(project, "notch.toml", f"slices = {listed}\n")
    code, out = ask(project, capsys, "check")
    assert code == 1 and re.search(rf"^- {re.escape(said)}$", out, re.MULTILINE), out
    assert ask(project, capsys, "render")[0] == 2


def test_an_item_of_an_unlisted_slice_takes_no_closing(project, capsys):
    """As with any finding of the item itself."""
    sliced(project, "desk", "site")
    kept = written(project)
    code, out = ask(project, capsys, "close", "B1", "--again")
    assert code == 2 and "B1 would be left with a finding" in out and "the slice desk is not one of" in out, out
    assert written(project) == kept


def test_an_empty_list_is_as_none(project):
    put(project, "notch.toml", "slices = []\n")
    assert ops.check(project)[1] == []
