"""The launcher `notch` after a merge: a card grown in a second pull request of its item, a branch whose work
`origin/main` already holds or that does not hold its tip, an item closed, and a closing taken out."""
import pytest
from conftest import git, notch, state
from test_notch import branch, detached, fetched, merged, squashed


def grow(root):
    """The card of B2 gains a fifth step, as a second pull request of the item would add it."""
    card = root / "cards" / "B2.toml"
    card.write_text(card.read_text(encoding="utf-8") + '\n[[step]]\ndo = "Guard the closing."\n'
                    'proof = ["notch"]\nproof_has = ["def closing"]\n', encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "grow the card")


def ticked(root, *ticks):
    for tick in ticks:
        assert notch(root, "step", *tick.split(":")).returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "tick")


def commit(root, path, text, message):
    (root / path).write_text(text, encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)


def changed(root, name):
    """A branch with a change of its own, merged into `main`."""
    git(root, "switch", "-q", "-c", name, "main")
    commit(root, f"{name}.txt", f"{name}\n", name)
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", f"merge {name}", name)


def closed_on_main(root):
    """The card completed by a merge and closed on `main` by a commit of its own; the merge it names."""
    merge = merged(root, "B2:3", "B2:4")
    assert notch(root, "close", "B2").returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "close B2")
    return merge


def reopen(root):
    """The closing taken out by hand, as `AGENTS.md` asks of a fix after a closing: its lines from `[closed]` down, with
    the blank line above them, and the pages drawn again."""
    path = root / "state" / "B2.toml"
    text = path.read_text(encoding="utf-8")
    path.write_text(text[:text.index("\n\n[closed]")] + "\n", encoding="utf-8", newline="\n")
    assert notch(root, "render").returncode == 0
    git(root, "add", "state", "pages")
    git(root, "commit", "-q", "-m", "chore: reopen B2")


def closed_on_branch(root):
    """The item's card completed on its branch and closed there, as `AGENTS.md` asks; the closing commit."""
    branch(root, "work", "B2:3", "B2:4")
    git(root, "switch", "-q", "work")
    fetched(root)
    assert notch(root, "close", "B2").returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "close B2")
    return git(root, "rev-parse", "HEAD").strip()


def reopened_apart(root):
    """A closing merged from the item's branch, then taken out by a pull request of its own, merged."""
    closed_on_branch(root)
    git(root, "switch", "-q", "-c", "undo")
    reopen(root)
    git(root, "switch", "-q", "main")
    for name in ("work", "undo"):
        git(root, "merge", "-q", "--no-ff", "-m", f"merge {name}", name)


def regrown(root):
    """A second pull request of the item, after a merge that completed its card: the card grows, and its step ticked."""
    merged(root, "B2:3", "B2:4")
    fetched(root)
    git(root, "switch", "-q", "-c", "again")
    grow(root)
    ticked(root, "B2:5")


def test_close_on_a_branch_that_follows_a_merge_takes_its_head(repo):
    regrown(repo)
    head = git(repo, "rev-parse", "HEAD").strip()
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{head}"]


def test_close_takes_a_proof_git_stores_with_other_line_ends(repo):
    """A user's `core.autocrlf`: the disk holds what HEAD holds with other line ends, and the closing goes on."""
    git(repo, "config", "core.autocrlf", "true")
    git(repo, "rm", "-q", "--cached", "-r", ".")
    git(repo, "reset", "-q", "--hard")
    regrown(repo)
    head = git(repo, "rev-parse", "HEAD").strip()
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{head}"]


def grown_by(root, proof):
    """A second pull request of the item, whose new step's proof is `proof`, with `def guard` in it."""
    merged(root, "B2:3", "B2:4")
    fetched(root)
    git(root, "switch", "-q", "-c", "again")
    card = root / "cards" / "B2.toml"
    card.write_text(card.read_text(encoding="utf-8") + f'\n[[step]]\ndo = "Guard it."\nproof = ["{proof}"]\n'
                    'proof_has = ["def guard"]\n', encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "grow the card")


def proof_ignored(root):
    """The new proof ignored, since its tick, by the repository's own exclude file: `git add -A` leaves it out, and
    `status` is clean."""
    grown_by(root, "src/books/guard.py")
    (root / "src" / "books" / "guard.py").write_text("def guard():\n    pass\n", encoding="utf-8")
    assert notch(root, "step", "B2", "5").returncode == 0
    (root / ".git" / "info" / "exclude").write_text("guard.py\n", encoding="utf-8")
    ticked(root)


def proof_unchanged(root):
    """The proof's term written to a file marked `assume-unchanged`: `status` is clean, and the commit lacks it."""
    grown_by(root, "src/books/model.py")
    git(root, "update-index", "--assume-unchanged", "src/books/model.py")
    model = root / "src" / "books" / "model.py"
    model.write_text(model.read_text(encoding="utf-8") + "def guard():\n    pass\n", encoding="utf-8")
    ticked(root, "B2:5")


def withdrawn(root):
    """A closing on the item's branch withdrawn before its merge: the item, open, closes on `main` after it."""
    closed_on_branch(root)
    reopen(root)
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge work", "work")


def grown_merged(root):
    regrown(root)
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge again", "again")


@pytest.mark.parametrize("setup", [grown_merged, withdrawn], ids=["a grown card", "a closing withdrawn"])
def test_close_on_main_takes_the_merge_that_completed_the_card_as_head_has_it(repo, setup):
    setup(repo)
    merge = git(repo, "rev-parse", "HEAD").strip()
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{merge}"]


def closed_and_moved_on(root):
    changed(root, "later")


def fix_not_reopened(root):
    fetched(root)
    git(root, "switch", "-q", "-c", "fix")
    commit(root, "fix.txt", "the fix\n", "fix")


@pytest.mark.parametrize("then", [closed_and_moved_on, fix_not_reopened], ids=["on main", "on a fix's branch"])
def test_close_refuses_a_closed_item(repo, then):
    merge = closed_on_main(repo)
    then(repo)
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and "is closed: a fix takes the closing out first" in done.stderr, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{merge}"]


def squashed_off_main(root):
    """The item's branch squashed into `main`, and a fetch: the branch's base on `origin/main` is the old one."""
    squashed(root)
    fetched(root)
    git(root, "switch", "-q", "work")


def fixed_apart(root):
    """A closing taken out by a merge, and a fix merged after it."""
    reopened_apart(root)
    changed(root, "fix")


def converted_apart(root):
    """A fix merged after a reopening, with a user's `textconv` that hides the closing from what git shows of the
    state."""
    with (root / ".git" / "info" / "attributes").open("a", encoding="utf-8") as attributes:
        attributes.write("state/*.toml diff=hide\n")
    git(root, "config", "diff.hide.textconv", "sed s/closed/hidden/")
    fixed_apart(root)


def grown_apart(root):
    """A closing taken out by a merge, and the card grown in a pull request merged after it."""
    reopened_apart(root)
    git(root, "switch", "-q", "-c", "more")
    grow(root)
    ticked(root, "B2:5")
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge more", "more")


def grown_after_reopening(root):
    """A closing taken out by a merge; a branch cut after it grows the card, ticks and closes."""
    reopened_apart(root)
    fetched(root)
    git(root, "switch", "-q", "-c", "more")
    grow(root)
    ticked(root, "B2:5")


def behind(root):
    """A branch cut after the merge, with a local `main` behind `origin/main`."""
    start = git(root, "rev-parse", "HEAD").strip()
    merged(root, "B2:3", "B2:4")
    fetched(root)
    git(root, "switch", "-q", "-c", "elsewhere")
    git(root, "branch", "-f", "main", start)


def dirty_off_main(root):
    detached(root)
    git(root, "switch", "-q", "work")
    (root / "stray.txt").write_text("not committed\n", encoding="utf-8")


def reverted_merge(root):
    """The item's merge reverted on `main`, and its branch closed after a fetch."""
    merge = merged(root, "B2:3", "B2:4")
    git(root, "revert", "-m", "1", "--no-edit", merge)
    fetched(root)
    git(root, "switch", "-q", "work")


def grown_after_closing(root):
    """The item closed on `main` in a closing pull request; its old branch grows the card, ticks and closes."""
    merged(root, "B2:3", "B2:4")
    assert notch(root, "close", "B2").returncode == 0
    git(root, "switch", "-q", "-c", "close-b2")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "close B2")
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge close-b2", "close-b2")
    fetched(root)
    git(root, "switch", "-q", "work")
    grow(root)
    ticked(root, "B2:5")


def closed_elsewhere(root):
    """The item's branch, with work of its own, open while another branch ticked the same steps and closed the item."""
    (root / "mine.txt").write_text("mine\n", encoding="utf-8")
    branch(root, "mine", "B2:3", "B2:4")
    closed_on_main(root)
    fetched(root)
    git(root, "switch", "-q", "mine")


def grown_twice(root):
    """Two second pull requests of the item, cut together after its merge: one merged, the other behind it."""
    merged(root, "B2:3", "B2:4")
    for name, ticks in (("one", ["B2:5"]), ("two", ["B2:5", "B2:6"])):
        git(root, "switch", "-q", "-c", name, "main")
        commit(root, f"{name}.txt", f"{name}\n", name)
        for _ in ticks:
            grow(root)
        ticked(root, *ticks)
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge one", "one")
    fetched(root)
    git(root, "switch", "-q", "two")


def proof_gone(root):
    """A proof taken out of the disk and of `HEAD`: the package, not the launcher, says it is missing."""
    detached(root)
    git(root, "switch", "-q", "work")
    git(root, "rm", "-q", "src/books/test_api.py")
    git(root, "commit", "-q", "-m", "drop a proof")


def fixed_unstepped(root):
    """After an early merge, a second pull request of the item with a fix and no step."""
    merged(root, "B2:3", "B2:4")
    fetched(root)
    git(root, "switch", "-q", "-c", "again")
    commit(root, "fix.txt", "the fix\n", "fix")


BASE, BEHIND, HIDDEN = "left origin/main: ", "origin/main's tip: merge origin/main first", "as the disk has it"
OPEN, SHUT = "close it on `main`", "a fix is a branch cut after the closing"


@pytest.mark.parametrize(("setup", "why"), [
    (squashed_off_main, BEHIND), (behind, BASE + OPEN), (dirty_off_main, "changes"), (reverted_merge, BEHIND),
    (fixed_apart, "opened again"), (converted_apart, "opened again"), (grown_apart, "opened again"),
    (grown_after_reopening, "opened again"), (grown_after_closing, BEHIND), (closed_elsewhere, BEHIND),
    (grown_twice, BEHIND), (proof_ignored, HIDDEN), (proof_unchanged, HIDDEN),
    (proof_gone, "does not exist"), (fixed_unstepped, BASE + OPEN), (reopened_apart, "opened again"),
], ids=["a branch squashed into main", "a local main behind", "a dirty branch", "a merge reverted on main",
        "a fix merged after a reopening", "a fix merged after a reopening, under a textconv",
        "a card grown after a reopening", "a branch grown after a reopening", "a card grown after its closing",
        "an item another branch closed", "two pull requests grown together", "a proof git ignores",
        "a proof marked unchanged", "a proof gone from disk and HEAD",
        "a fix with no step after an early merge", "a reopening merged alone"])
def test_close_refuses(repo, setup, why):
    setup(repo)
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and why in done.stderr, done.stderr
    assert "closed" not in state(repo, "B2")


def fixed_after_a_reopening(root):
    """A closing taken out by a pull request merged alone, and a fix cut after it."""
    reopened_apart(root)
    fetched(root)
    git(root, "switch", "-q", "-c", "fix")
    commit(root, "fix.txt", "the fix\n", "fix")


@pytest.mark.parametrize(("setup", "why"), [
    (fixed_unstepped, "a fix is a step its card grows by"),
    (fixed_after_a_reopening, "opened again: ask the author"),
    (squashed, "not a merge: ask the author for --commit"),
], ids=["a fix with no step after an early merge", "a fix after a reopening merged alone", "a squash on main"])
def test_close_refuses_with_the_route(repo, setup, why):
    """A refusal off the route names the route, and leaves `--commit` to the author's word."""
    setup(repo)
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and why in done.stderr, done.stderr
    assert "closed" not in state(repo, "B2")
