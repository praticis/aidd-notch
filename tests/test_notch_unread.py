"""A card or a state that git holds and that is no TOML: `./notch close` refuses it, names it, and says the way out."""
import pytest
from conftest import git, notch, state
from test_notch import fetched
from test_notch_routes import closed_on_main, commit, reopen, ticked

SLIP, BYTE, DEEP = b"= broken\n", b"# \xe9\n", b"deep = " + b"[" * 9999 + b"]" * 9999 + b"\n"
CARD, STATE = "cards/B2.toml", "state/B2.toml"


def spoiled(root, rel, what):
    """A commit whose file at `rel` is no TOML: its hash, and the sound bytes the file had."""
    path = root / rel
    sound = path.read_bytes()
    path.write_bytes(what + sound)
    git(root, "commit", "-q", "-a", "-m", "a slip")
    return git(root, "rev-parse", "HEAD").strip(), sound


def mended(root, rel, sound):
    (root / rel).write_bytes(sound)
    git(root, "commit", "-q", "-a", "-m", "the slip mended")


@pytest.mark.parametrize("rel", [CARD, STATE])
@pytest.mark.parametrize("what", [SLIP, BYTE, DEEP], ids=["a slip", "a byte that is not UTF-8", "a list too deep"])
def test_close_refuses_what_head_holds_and_does_not_read(repo, rel, what):
    ticked(repo, "B2:3", "B2:4")
    spoiled(repo, rel, what)
    before = (repo / STATE).read_bytes()
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and f"notch: HEAD:{rel} is no TOML (" in done.stderr, done.stderr
    assert "): fix it and commit it, or see what git hides or converts" in done.stderr and "Trace" not in done.stderr
    assert (repo / STATE).read_bytes() == before


def before_the_branch(root):
    slip, sound = spoiled(root, STATE, SLIP)
    mended(root, STATE, sound)
    fetched(root)
    git(root, "switch", "-q", "-c", "work")
    ticked(root, "B2:3", "B2:4")
    return slip


def at_the_tip(root):
    slip, sound = spoiled(root, STATE, SLIP)
    fetched(root)
    git(root, "switch", "-q", "-c", "work")
    mended(root, STATE, sound)
    ticked(root, "B2:3", "B2:4")
    return slip


def on_main(root):
    slip = before_the_branch(root)
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", "merge work", "work")
    return slip


def under_a_closing(root):
    """A fix to an item closed at `origin/main`'s tip, whose card there has a slip."""
    closed_on_main(root)
    slip, sound = spoiled(root, CARD, SLIP)
    fetched(root)
    git(root, "switch", "-q", "-c", "fix")
    mended(root, CARD, sound)
    reopen(root)
    commit(root, "fix.txt", "the fix\n", "fix")
    return slip


@pytest.mark.parametrize(("setup", "rel"), [(before_the_branch, STATE), (at_the_tip, STATE), (on_main, STATE),
                                            (under_a_closing, CARD)])
def test_close_refuses_a_past_it_cannot_read_and_leaves_the_commit_to_the_author(repo, setup, rel):
    """A state that `main` had, mended since, may hold a closing taken out later, and the card of a closed item, what
    the closing attested: only the author can tell."""
    slip = setup(repo)
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and f"notch: {slip}:{rel} is no TOML (" in done.stderr, done.stderr
    assert "at line 1" in done.stderr and "): ask the author for --commit" in done.stderr
    assert "closed" not in state(repo, "B2")
    done = notch(repo, "close", "B2", "--commit", f"shelf@{git(repo, 'rev-parse', 'HEAD').strip()}")
    assert done.returncode == 0 and "closed" in state(repo, "B2"), done.stderr


def test_a_card_mended_on_the_branch_closes_when_the_item_was_never_closed(repo):
    """What `origin/main`'s card asked matters only to a fix after a closing: with none, its slip stops nothing."""
    _, sound = spoiled(repo, CARD, SLIP)
    fetched(repo)
    git(repo, "switch", "-q", "-c", "work")
    mended(repo, CARD, sound)
    ticked(repo, "B2:3", "B2:4")
    done = notch(repo, "close", "B2")
    assert done.returncode == 0 and "closed" in state(repo, "B2"), done.stderr
