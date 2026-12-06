"""The example project (examples/shelf) through the command line: as it is, with one mistake at a time, and through an
ordinary change."""
import pytest
from conftest import run, swap


def test_the_example_has_no_finding_and_says_where_the_work_stands(project, capsys):
    code, out = run(project, capsys, "check")
    assert code == 0 and "No finding." in out and "8 items in 2 families, 3 cards" in out
    code, out = run(project, capsys, "status")
    assert code == 0 and "Done: B1" in out and "B2 (2 of 4 steps); next step: 3." in out
    assert "Can start: B3 (has a card)" in out and "Waiting: B4 ← B2, B3; E1 ← B4; E2 ← E1" in out


def test_render_writes_the_pages_the_example_already_holds(project, capsys):
    before = {p.relative_to(project): p.read_bytes() for p in (project / "pages").rglob("*") if p.is_file()}
    assert run(project, capsys, "render")[0] == 0
    after = {p.relative_to(project): p.read_bytes() for p in (project / "pages").rglob("*") if p.is_file()}
    assert before == after and len(after) == 7


MISTAKES = [
    ("a key with the wrong name", False, "roadmap/base.toml: B4: unknown key `depend_on`",
     lambda r: swap(r, "roadmap/base.toml", 'depends_on = ["B2", "B3"]', 'depend_on = ["B2", "B3"]')),
    ("a dependency that is no item", True, "roadmap/delivery.toml: E1: depends on B9, which is no item",
     lambda r: swap(r, "roadmap/delivery.toml", 'depends_on = ["B4"]\nnot_to_do', 'depends_on = ["B9"]\nnot_to_do')),
    ("a cycle of dependencies", True, "a cycle of dependencies: B2 → B4 → B2",
     lambda r: swap(r, "roadmap/base.toml", 'depends_on = ["B1"]\nnot_to_do', 'depends_on = ["B1", "B4"]\nnot_to_do')),
    ("a page edited by hand", False, "pages/roadmap/base.md: STALE PAGE",
     lambda r: swap(r, "pages/roadmap/base.md", "- [ ] B3", "- [x] B3")),
    ("an item changed after its card was written", True, "cards/B2.toml: STALE CARD: item B2 changed",
     lambda r: swap(r, "roadmap/base.toml", "withdrawing a book takes it off the list",
                    "withdrawing a book asks for the reason, and takes it off the list")),
    ("a step ticked without its proof", True, "cards/B2.toml: step 3: no proof holds `def withdraw`",
     lambda r: swap(r, "state/B2.toml", '2 = { on = "2026-11-25", by = "agent", mark = "f8017ece" }\n',
                    '2 = { on = "2026-11-25", by = "agent", mark = "f8017ece" }\n'
                    '3 = { on = "2026-11-28", by = "agent", mark = "3bc8d475" }\n')),
    ("a value that hides text on the page", True,
     "pages/roadmap/base.md: roadmap/base.toml: B4: title: holds raw HTML or a comment, which the page hides",
     lambda r: swap(r, "roadmap/base.toml", 'title = "Loan and return: a book leaves with a reader and comes back"',
                    'title = "Loan and return <!-- due date -->"')),
]


@pytest.mark.parametrize("rendered, finding, edit", [m[1:] for m in MISTAKES], ids=[m[0] for m in MISTAKES])
def test_a_mistake_is_found(project, capsys, rendered, finding, edit):
    edit(project)
    if rendered:   # whoever edits the data writes the pages again; a page or a key's name is checked as it stands
        assert run(project, capsys, "render")[0] == 0
    code, out = run(project, capsys, "check")
    assert code == 1 and finding in out


B3_DONE = "a reader is added with a name and a document, and the same document does not enter twice"
MAP_ABOUT = ("Shelf is a made-up lending system for a neighborhood library. It exists only as an example: what matters "
             "here is the shape of the roadmap, not the product.")
BASE_ABOUT = "What must exist for a book to leave with a reader and come back."


def test_a_done_when_text_is_a_finding(project, capsys):
    swap(project, "roadmap/base.toml", f'done_when = ["{B3_DONE}"]', f'done_when = "{B3_DONE}"')
    code, out = run(project, capsys, "check")
    assert code == 1 and "roadmap/base.toml: B3: `done_when` is not of the expected kind (strs)" in out, out


def test_a_page_without_about_draws_no_line(project, capsys):
    pages = project / "pages"
    roadmap = (pages / "ROADMAP.md").read_text(encoding="utf-8")
    base = (pages / "roadmap" / "base.md").read_text(encoding="utf-8")
    swap(project, "roadmap/map.toml", f'about = "{MAP_ABOUT}"\n', "")
    swap(project, "roadmap/map.toml", f'about = "{BASE_ABOUT}"\n', "")
    assert run(project, capsys, "render")[0] == 0
    assert (pages / "ROADMAP.md").read_text(encoding="utf-8") == roadmap.replace(f"> {MAP_ABOUT}\n>\n", "").replace(
        f"(roadmap/base.md): {BASE_ABOUT} *(", "(roadmap/base.md) *(")
    assert (pages / "roadmap" / "base.md").read_text(encoding="utf-8") == base.replace(f"> {BASE_ABOUT}\n>\n", "")
    assert run(project, capsys, "check")[0] == 0

def test_a_step_is_ticked_by_the_tool_and_the_pages_follow(project, capsys):
    api = project / "src" / "books" / "api.py"
    api.write_text(api.read_text(encoding="utf-8") + "\n\ndef withdraw(number):\n    BOOKS[number].on_shelf = False\n",
                   encoding="utf-8", newline="\n")
    card = (project / "cards" / "B2.toml").read_bytes()
    code, out = run(project, capsys, "step", "B2", "3", "--by", "agent", "--on", "2026-11-28")
    assert code == 0 and "B2: step 3 ticked" in out
    ticks = (project / "state" / "B2.toml").read_text(encoding="utf-8")
    assert '3 = { on = "2026-11-28", by = "agent", mark = "3bc8d475" }' in ticks
    assert (project / "cards" / "B2.toml").read_bytes() == card
    assert "3 of 4 steps; next step: **4.**" in (project / "pages" / "STANDING.md").read_text(encoding="utf-8")
    assert run(project, capsys, "check")[0] == 0


def test_what_cannot_be_done_ends_in_2(project, capsys):
    assert run(project, capsys, "step", "B4", "1", "--by", "someone")[0] == 2
    assert run(project, capsys, "close", "B2", "--by", "author", "--commit", "shelf@1234567")[0] == 2
    swap(project, "roadmap/base.toml", 'id = "B5"', 'id = "b5"')
    assert run(project, capsys, "render")[0] == 2 and run(project, capsys, "status")[0] == 2
