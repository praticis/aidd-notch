"""An item that closes with no card: the record `close --no-card` writes, what it refuses, how `check` judges a record
written by hand, and what a card that comes after, or a card taken out, leaves."""
import datetime

import pytest
from conftest import ask, git, put, state, swap, written

from aidd_notch import ops
from aidd_notch.findings import say

ITEMS = '''
[[item]]
id = "B9"
title = "The sign at the door, with the opening hours"
done_when = ["the sign is on the door"]
verified_by = "anyone"
depends_on = ["B1"]

[[item]]
id = "B10"
title = "The sign at the desk"
done_when = ["the sign is on the desk"]
verified_by = "anyone"
depends_on = ["B9"]
'''
B9_CARD = '''item = "B9"
item_mark = "{mark}"
executes = "anyone"
repos = ["shelf"]
ordered = true

[[step]]
do = "Print the sign."
proof = ["docs/architecture.md"]
'''
CLOSE = ("close", "B9", "--no-card", "--by", "author", "--commit", "shelf@1234567")
HAS = ("a closing with no card has one commit or, when `notch.toml` declares repositories, at most one of each of "
       "those")


@pytest.fixture
def project(project, capsys):
    """The example, with an item that has no card after a closed one, and another after it."""
    with (project / "roadmap" / "base.toml").open("a", encoding="utf-8", newline="\n") as file:
        file.write(ITEMS)
    assert ask(project, capsys, "render")[0] == 0
    return project


def mark(root, capsys, name):
    return next(line.split()[2] for line in ask(root, capsys, "marks")[1].splitlines() if line.startswith(f"{name} @"))


def record(root, capsys, name, **changed):
    """A record of a closing with no card, as the tool writes it, but for the lines given; one given as none is out."""
    lines = {"on": '"2026-12-01"', "by": '"author"', "item_mark": f'"{mark(root, capsys, name)}"',
             "commits": '["shelf@1234567"]', "no_card": "true", **changed}
    put(root, f"state/{name}.toml", "[closed]\n" + "".join(f"{key} = {text}\n" for key, text in lines.items() if text))


def judged(root, capsys):
    """The findings of the data as `check` says them, the pages written first."""
    assert ask(root, capsys, "render")[0] == 0
    return [say(f) for f in ops.check(root)[1]]


def test_an_item_with_no_card_closes(project, capsys):
    """Closed with no card and a commit its git has: the state holds only the closing, the page says its commits, the
    next item can start, and an edit of the item is settled by a closing again, which keeps that it had none."""
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "start")
    commit = f"shelf@{git(project, 'rev-parse', 'HEAD').strip()}"
    before = sorted((project / "cards").iterdir())
    assert ask(project, capsys, "close", "B9", "--no-card", "--by", "author", "--commit", commit, "--on", "2026-12-01") == (
        0, "B9: the closing is written in state/B9.toml\n")
    assert (project / "state" / "B9.toml").read_text(encoding="utf-8") == (
        f'[closed]\non = "2026-12-01"\nby = "author"\nitem_mark = "{mark(project, capsys, "B9")}"\n'
        f'commits = ["{commit}"]\nno_card = true\n')
    assert ops.check(project)[1] == [] and sorted((project / "cards").iterdir()) == before
    page = (project / "pages" / "roadmap" / "base.md").read_text(encoding="utf-8")
    assert "- [x] B9 " in page and f"  - **State:** done on 2026-12-01 (no card; commits: `{commit}`)\n" in page
    said = ask(project, capsys, "status")[1]
    assert "Done: B1, B9\n" in said and "B10 (no card: write the card first)" in said and "No card: B4, B10" in said
    swap(project, "roadmap/base.toml", "the sign is on the door", "the sign is on the door, in print")
    assert judged(project, capsys)[0].startswith("state/B9.toml: B9: ITEM CHANGED AFTER CLOSING")
    assert ask(project, capsys, "close", "B9", "--again")[0] == 0 and ops.check(project)[1] == []
    assert state(project, "B9")["closed"] == {"on": "2026-12-01", "by": "author", "commits": [commit], "no_card": True,
                                              "item_mark": mark(project, capsys, "B9")}


def test_a_closing_with_no_card_asks_its_commit_of_git(project, capsys):
    git(project, "init", "-q", "-b", "main")
    code, out = ask(project, capsys, *CLOSE)
    assert code == 2 and "- shelf@1234567: no such commit in " in out and not (project / "state" / "B9.toml").exists()


NO_CARD = "has no card with every step ticked"
TWO = ("--by", "author", "--commit", "shelf@1234567", "--commit", "shelf@7654321")
REFUSED = [
    ("without the flag", [], [arg for arg in CLOSE if arg != "--no-card"], f"B9 {NO_CARD}: `--no-card` closes an item with none\n"),
    ("the flag, closing again", [CLOSE], ("close", "B9", "--again", "--no-card"), "give no --no-card"),
    ("closed already", [CLOSE], CLOSE, "B9 is closed"),
    ("again, not closed", [], ("close", "B9", "--again"), "B9 is not closed"),
    ("a sketch", [], ("close", "B5", *CLOSE[2:]), "- state/B5.toml: B5: closes a sketch\n"),
    ("a dependency still open", [], ("close", "B10", *CLOSE[2:]), "- state/B10.toml: B10: closed before B9\n"),
    ("an item with a card", [], ("close", "B3", *CLOSE[2:]), "B3 has a card: close it without --no-card"),
    ("an item with a card and no tick", [], ("close", "B3", "--by", "author", "--commit", "shelf@1234567"), f"B3 {NO_CARD}\n"),
    ("an item with a card, closed", [], ("close", "B1", *CLOSE[2:]), "B1 is closed"),
    ("the ticks of a card taken out", [lambda root: (root / "cards" / "B2.toml").unlink()], ("close", "B2", *CLOSE[2:]),
     f"B2 {NO_CARD}\n"),
    ("no such item", [], ("close", "B99", *CLOSE[2:]), "B99 is no item"),
    ("no one", [], ("close", "B9", "--no-card", "--commit", "shelf@1234567"), "needs --by"),
    ("no commit", [], ("close", "B9", "--no-card", "--by", "author"), "needs a --commit"),
    ("two commits of one repository", [], ("close", "B9", "--no-card", *TWO), f"- state/B9.toml: B9: {HAS}\n"),
    ("two repositories, none declared", [], (*CLOSE, "--commit", "site@7654321"), f"- state/B9.toml: B9: {HAS}\n"),
    ("a commit of a repository not declared",
     [lambda root: put(root, "notch.toml", '[[repo]]\nname = "main"\npath = "."\n')], CLOSE, HAS),
]


@pytest.mark.parametrize("before, args, why", [case[1:] for case in REFUSED], ids=[case[0] for case in REFUSED])
def test_what_a_closing_with_no_card_refuses(project, capsys, known, before, args, why):
    for change in before:
        assert callable(change) and change(project) is None or ask(project, capsys, *change)[0] == 0
    files = written(project)
    code, out = ask(project, capsys, *args)
    assert code == 2 and why in out and written(project) == files, out


JUDGED = [
    ("as the tool writes it", "B9", {}, []),
    ("another mark", "B9", {"item_mark": '"00000000"'}, ["B9: ITEM CHANGED AFTER CLOSING"]),
    ("two commits of one repository", "B9", {"commits": '["shelf@1234567", "shelf@7654321"]'}, [f"B9: {HAS}"]),
    ("two repositories, none declared", "B9", {"commits": '["shelf@1234567", "site@7654321"]'}, [f"B9: {HAS}"]),
    ("a dependency still open", "B10", {}, ["B10: closed before B9"]),
    ("a sketch", "B5", {}, ["B5: closes a sketch", "B5: closed before B2"]),
    ("without saying it had no card", "B9", {"no_card": None}, ["is the state of an item with no card"]),
    ("saying it had one", "B9", {"no_card": "false"}, ["is the state of an item with no card"]),
    ("laid out otherwise", "B9", {"no_card": "true  "}, ["is not in the form the tool writes it in"]),
]


@pytest.mark.parametrize("name, changed, lines", [case[1:] for case in JUDGED], ids=[case[0] for case in JUDGED])
def test_a_record_with_no_card_is_judged(project, capsys, name, changed, lines):
    """A record written by hand: each mistake but a commit no git has is a finding, and one alone."""
    record(project, capsys, name, **changed)
    found = judged(project, capsys)
    assert len(found) == len(lines), found
    assert all(one.startswith(f"state/{name}.toml: {line}") for one, line in zip(found, lines)), found


def test_repositories_declared_each_have_one_commit(project, capsys):
    put(project, "notch.toml", '[[repo]]\nname = "shelf"\npath = "."\n\n[[repo]]\nname = "site"\npath = "../site"\n')
    record(project, capsys, "B9", commits='["shelf@1234567", "site@7654321"]')
    assert judged(project, capsys) == []
    for commits in ('["other@1234567"]', '["site@1234567", "site@7654321"]'):
        record(project, capsys, "B9", commits=commits)
        assert judged(project, capsys) == [f"state/B9.toml: B9: {HAS}"]


def test_a_sketch_closed_frees_no_one(project, capsys):
    """A sketch has no end to reach: a record that closes it leaves it a sketch, and what depends on it waiting."""
    swap(project, "roadmap/base.toml", 'depends_on = ["B9"]', 'depends_on = ["B5"]')
    record(project, capsys, "B5")
    said = ask(project, capsys, "status")[1]
    assert "Done: B1\n" in said and "B10 ← B5" in said and "Sketches (no `done_when`): B5" in said


def test_the_closing_of_no_item_is_one_finding(project, capsys):
    record(project, capsys, "B9", no_card="true  ")
    (project / "state" / "B9.toml").rename(project / "state" / "B99.toml")
    assert judged(project, capsys) == ["state/B99.toml: is the state of an item that does not exist"]


def test_a_closed_card_taken_out_is_found(project, capsys):
    """The card of a closed item deleted with its ticks leaves a closing that does not say it had no card; one that says
    so by hand, over the ticks, closes nothing."""
    text = (project / "state" / "B1.toml").read_text(encoding="utf-8")
    (project / "cards" / "B1.toml").unlink()
    assert "state/B1.toml: is the state of an item with no card" in judged(project, capsys)
    for left in (text[text.index("[closed]"):], f"{text}no_card = true\n"):
        put(project, "state/B1.toml", left)
        assert "state/B1.toml: is the state of an item with no card" in judged(project, capsys)
        assert "Done: none\n" in ask(project, capsys, "status")[1]


def test_a_card_that_comes_after_is_one_finding(project, capsys, known):
    """The item stays closed until someone takes out the card, or the state, which opens it."""
    assert ask(project, capsys, *CLOSE)[0] == 0
    put(project, "cards/B9.toml", B9_CARD.format(mark="00000000"))
    swap(project, "roadmap/base.toml", "the sign is on the door", "the sign is on the door, in print")
    after = ("cards/B9.toml: was closed with no card, and has one now: take out the card, or the state, which reopens it")
    assert judged(project, capsys) == [after]
    assert "Done: B1, B9\n" in ask(project, capsys, "status")[1]
    for args, why in ((("step", "B9", "1", "--by", "agent"), "B9 is closed"),
                      (("close", "B9", "--again"), "B9 was closed with no card, and has one now"), (CLOSE, "B9 is closed")):
        code, out = ask(project, capsys, *args)
        assert code == 2 and why in out, out
    shut = (project / "state" / "B9.toml").read_text(encoding="utf-8")
    swap(project, "roadmap/base.toml", "the sign is on the door, in print", "the sign is on the door")
    (project / "cards" / "B9.toml").unlink()
    assert judged(project, capsys) == []
    put(project, "cards/B9.toml", B9_CARD.format(mark=mark(project, capsys, "B9")))
    (project / "state" / "B9.toml").unlink()
    assert judged(project, capsys) == [] and "B9 (has a card)" in ask(project, capsys, "status")[1]
    today = datetime.date.today().isoformat()
    put(project, "state/B9.toml", f'[done]\n1 = {{ on = "{today}", by = "agent", mark = "00000000" }}\n\n{shut}')
    assert "state/B9.toml: is not in the form the tool writes it in" in judged(project, capsys)


def test_the_state_of_an_item_with_no_card_is_guarded(project, capsys, known):
    """What stands where the state of an item with no card is, or where a write puts its partial copy, stops each write
    before it, as at the state of a card: a link, though what it leads to reads, and a folder."""
    record(project, capsys, "B9")
    (project / "state" / "B9.toml").rename(project / "B9.toml")
    (project / "state" / "B9.toml").symlink_to("../B9.toml")
    (project / "state" / "B10.toml.partial").mkdir()
    kept = (project / "B9.toml").read_bytes()
    for args in (("close", "B9", "--again"), ("render",), ("step", "B3", "1", "--by", "agent")):
        code, out = ask(project, capsys, *args)
        assert code == 2 and "- state/B9.toml: stands in the way of a write: a symbolic link" in out, out
        assert "- state/B10.toml.partial: stands in the way of a write: a link or a folder" in out, out
    assert (project / "B9.toml").read_bytes() == kept and (project / "state" / "B9.toml").is_symlink()
