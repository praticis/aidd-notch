"""The launcher `notch` on a fix to a merged closing: the closing taken out on the fix's branch, the fix, and a first
close again; and what is not a fix, but a reopening alone or more work."""
import hashlib
import re

import pytest
from conftest import git, notch, state, swap
from test_notch import fetched
from test_notch_routes import (BASE, BEHIND, HIDDEN, SHUT, changed, closed_on_main, commit, grow, grown_apart, reopen,
                                reopened_apart, ticked)


def reopened_only(root):
    """A branch cut after a closing merged, which takes it out and fixes nothing."""
    closed_on_main(root)
    fetched(root)
    git(root, "switch", "-q", "-c", "fix")
    reopen(root)


def fix_after_closing(root):
    """A branch cut after a closing merged, which takes it out for a fix."""
    reopened_only(root)
    commit(root, "fix.txt", "the fix\n", "fix")


def fix_after_a_fix(root):
    """A second fix, after a fix to a closing merged with its own closing: only that closing is taken out."""
    fix_after_closing(root)
    assert notch(root, "close", "B2").returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "close B2 again")
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge fix", "fix")
    fetched(root)
    git(root, "switch", "-q", "-c", "fix2")
    reopen(root)
    commit(root, "fix2.txt", "the second fix\n", "fix again")


def fix_brought_up_to_date(root):
    """A fix to a closing that merges a `main` moved on, as the ruleset asks before its merge."""
    fix_after_closing(root)
    changed(root, "other")
    fetched(root)
    git(root, "switch", "-q", "fix")
    git(root, "merge", "-q", "--no-ff", "-m", "merge main", "main")


def digest(path):
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()[:8]


def renew(root, card, old, new):
    path = root / "cards" / f"{card}.toml"
    commit(root, f"cards/{card}.toml", path.read_text(encoding="utf-8").replace(old, new), f"{card} reads it now")


def renewed_only(root):
    """A closing taken out after a file its card tells to read moved on; the reopened card reads it as it is now."""
    closed_on_main(root)
    doc = root / "docs" / "architecture.md"
    old = digest(doc)
    commit(root, "docs/architecture.md", doc.read_text(encoding="utf-8") + "\nMoved on.\n", "a later item")
    renew(root, "B3", old, digest(doc))
    fetched(root)
    git(root, "switch", "-q", "-c", "fix")
    reopen(root)
    renew(root, "B2", old, digest(doc))


def fix_after_a_read_moved(root):
    """A fix to a closing after a file its card tells to read moved on."""
    renewed_only(root)
    commit(root, "fix.txt", "the fix\n", "fix")


def reword(root):
    base = root / "roadmap" / "base.toml"
    text = base.read_text(encoding="utf-8").replace("add, list and withdraw", "add, list and take out")
    commit(root, "roadmap/base.toml", text, "reword B2")


def follow(root):
    """The card of B2 renews its mark of the item."""
    item = re.search(r"^B2 @ ([0-9a-f]{8})", notch(root, "marks").stdout, re.MULTILINE).group(1)
    card = root / "cards" / "B2.toml"
    text = re.sub(r'item_mark = "[0-9a-f]{8}"', f'item_mark = "{item}"', card.read_text(encoding="utf-8"))
    commit(root, "cards/B2.toml", text, "the card follows the item")


def fix_after_an_edit(root):
    """A fix to a closing after its item was reworded and the closing recorded again: the closing, as recorded last, is
    taken out."""
    closed_on_main(root)
    reword(root)
    assert notch(root, "close", "B2", "--again").returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "chore: record B2 reworded")
    fetched(root)
    git(root, "switch", "-q", "-c", "fix")
    reopen(root)
    follow(root)
    commit(root, "fix.txt", "the fix\n", "fix")


@pytest.mark.parametrize("setup", [fix_after_closing, fix_after_a_read_moved, fix_after_an_edit, fix_after_a_fix,
                                   fix_brought_up_to_date],
                         ids=["a fix to a merged closing", "a fix after a read moved", "a fix after an edit recorded",
                              "a fix after a fix", "a fix brought up to date"])
def test_close_on_a_fix_takes_its_head(repo, setup):
    setup(repo)
    head = git(repo, "rev-parse", "HEAD").strip()
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{head}"]


def noted_only(root):
    """A closing taken out with a note in the roadmap, and no fix."""
    reopened_only(root)
    base = root / "roadmap" / "base.toml"
    commit(root, "roadmap/base.toml", base.read_text(encoding="utf-8") + "# a note\n", "a note")


def fix_grown(root):
    """A fix to a merged closing that grows the card: a new item, not a fix."""
    fix_after_closing(root)
    grow(root)
    ticked(root, "B2:5")


def fix_edited(root):
    """A fix to a merged closing that rewords its item: a new item, not a fix."""
    fix_after_closing(root)
    reword(root)
    follow(root)


def fix_restepped(root):
    """A fix to a merged closing that rewords a step, and keeps their number: a new item, not a fix."""
    fix_after_closing(root)
    swap(root, "cards/B2.toml", "without erasing its history", "and keeping its history")
    git(root, "commit", "-q", "-am", "reword a step")


def fix_squashed(root):
    """A fix to a merged closing squashed into `main`, and closed on its branch after a fetch."""
    fix_after_closing(root)
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--squash", "fix")
    git(root, "commit", "-q", "-m", "squash fix")
    fetched(root)
    git(root, "switch", "-q", "fix")


def parallel_fixes(root):
    """Two fixes to one closing, cut together: the first closed on its branch and merged, the second behind it."""
    closed_on_main(root)
    fetched(root)
    for name in ("fix", "fix2"):
        git(root, "switch", "-q", "-c", name, "main")
        commit(root, f"{name}.txt", f"{name}\n", name)
        reopen(root)
    git(root, "switch", "-q", "fix")
    assert notch(root, "close", "B2").returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "close B2 again")
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge fix", "fix")
    fetched(root)
    git(root, "switch", "-q", "fix2")


@pytest.mark.parametrize(("setup", "why"), [
    (reopened_only, BASE + SHUT), (fix_grown, BASE + SHUT), (fix_edited, BASE + SHUT),
    (fix_restepped, BASE + SHUT), (fix_squashed, BEHIND), (renewed_only, BASE + SHUT), (noted_only, BASE + SHUT),
    (parallel_fixes, BEHIND),
], ids=["a reopening with no fix", "a fix that grows the card", "a fix that rewords the item",
        "a fix that rewords a step", "a fix squashed into main", "a reopening that renews a mark",
        "a reopening with a note in the roadmap", "two fixes cut together"])
def test_close_refuses_what_is_not_a_fix(repo, setup, why):
    setup(repo)
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and why in done.stderr, done.stderr
    assert "closed" not in state(repo, "B2")


def test_close_refuses_a_fix_whose_proof_git_hides(repo):
    """A fix to a proof of a step before the last, marked `assume-unchanged`: `status` is clean, and `HEAD` lacks it."""
    fix_after_closing(repo)
    git(repo, "update-index", "--assume-unchanged", "src/books/api.py")
    api = repo / "src" / "books" / "api.py"
    api.write_text(api.read_text(encoding="utf-8") + "def withdraw_fixed():\n    pass\n", encoding="utf-8")
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and HIDDEN in done.stderr, done.stderr
    assert "closed" not in state(repo, "B2")


def shallow_branch(repo, tmp_path):
    """A clone of one commit, after a reopening merged alone: the closing before it is out of its history."""
    reopened_apart(repo)
    root = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "--depth", "1", f"file://{repo}", str(root))
    git(root, "switch", "-q", "-c", "more")
    grow(root)
    ticked(root, "B2:5")
    return root


def shallow_main(repo, tmp_path):
    """A clone of two commits of `main`, after a card grown past a reopening merged alone."""
    grown_apart(repo)
    root = tmp_path / "shallow"
    git(tmp_path, "clone", "-q", "--depth", "2", f"file://{repo}", str(root))
    return root


@pytest.mark.parametrize("setup", [shallow_branch, shallow_main], ids=["on a branch", "on main"])
def test_close_refuses_a_shallow_clone(repo, tmp_path, setup):
    """A shallow clone hides a closing taken out before its boundary, and would close an item opened again."""
    root = setup(repo, tmp_path)
    done = notch(root, "close", "B2")
    assert done.returncode == 2 and "shallow" in done.stderr, done.stderr
    assert "closed" not in state(root, "B2")
