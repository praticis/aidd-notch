"""The launcher `notch`, on a copy of the example in a git repository of its own: what it fills in, and what it refuses.
The copy's undone steps are proven before its first commit, as the work would have them."""
import subprocess
import tomllib
from pathlib import Path

import pytest
from conftest import ENV, git, notch


def state(root: Path, name: str) -> dict:
    path = root / "state" / f"{name}.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def branch(root: Path, name: str, *ticks: str) -> None:
    """A branch off `main` that ticks the given steps, `ID:N`, one commit."""
    git(root, "switch", "-q", "-c", name, "main")
    for tick in ticks:
        assert notch(root, "step", *tick.split(":")).returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", f"{name}: tick")
    git(root, "switch", "-q", "main")


def merged(root: Path, *ticks: str) -> str:
    branch(root, "work", *ticks)
    git(root, "merge", "-q", "--no-ff", "-m", "merge work", "work")
    return git(root, "rev-parse", "HEAD").strip()


def fetched(root: Path) -> None:
    """`origin/main` where `main` is now, as a fetch would leave it: the copy has no remote."""
    git(root, "update-ref", "refs/remotes/origin/main", "main")


def test_a_command_goes_to_the_tool_on_the_launcher_root(repo):
    done = notch(repo, "status")
    assert done.returncode == 0 and "Done: B1" in done.stdout, done.stdout + done.stderr


def test_step_is_by_an_agent_unless_told_otherwise(repo):
    assert notch(repo, "step", "B2", "3").returncode == 0
    assert notch(repo, "step", "B2", "4", "--author").returncode == 0
    assert [state(repo, "B2")["done"][n]["by"] for n in ("3", "4")] == ["agent", "author"]
    assert notch(repo, "step", "B2", "3", "--again", "--by", "reviewer").returncode == 0
    assert state(repo, "B2")["done"]["3"]["by"] == "reviewer"


def test_close_takes_the_merge_that_completed_the_card_and_commits_nothing(repo):
    merge = merged(repo, "B2:3", "B2:4")
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{merge}"]
    assert state(repo, "B2")["closed"]["by"] == "author"
    assert git(repo, "rev-parse", "HEAD").strip() == merge


def test_close_finds_that_merge_after_main_moved_on(repo):
    merge = merged(repo, "B2:3", "B2:4")
    branch(repo, "later", "B3:1")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge later", "later")
    assert notch(repo, "close", "B2").returncode == 0
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{merge}"]


def test_close_takes_a_merge_that_ticked_the_last_step_itself(repo):
    branch(repo, "work", "B2:3")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "work")
    assert notch(repo, "step", "B2", "4").returncode == 0
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "merge work, with the last tick")
    merge = git(repo, "rev-parse", "HEAD").strip()
    assert notch(repo, "close", "B2").returncode == 0
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{merge}"]


def test_close_on_a_card_ticked_out_of_order(repo):
    merge = merged(repo, "B3:3", "B3:1", "B3:2")
    assert notch(repo, "close", "B3").returncode == 0
    assert state(repo, "B3")["closed"]["commits"] == [f"shelf@{merge}"]


def test_close_on_the_item_branch_takes_its_head_and_commits_nothing(repo):
    fetched(repo)
    branch(repo, "work", "B2:3", "B2:4")
    git(repo, "switch", "-q", "work")
    head = git(repo, "rev-parse", "HEAD").strip()
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{head}"]
    assert state(repo, "B2")["closed"]["by"] == "author"
    assert git(repo, "rev-parse", "HEAD").strip() == head


def test_close_on_a_branch_updated_from_main_takes_its_head(repo):
    branch(repo, "work", "B2:3", "B2:4")
    # `main` moves outside `pages/`, so that the update merges with no conflict.
    (repo / "notes.txt").write_text("main moved on\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "main moves")
    fetched(repo)
    git(repo, "switch", "-q", "work")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge main", "main")
    head = git(repo, "rev-parse", "HEAD").strip()
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{head}"]


def test_close_keeps_a_commit_it_is_given(repo):
    start = git(repo, "rev-parse", "HEAD").strip()
    branch(repo, "work", "B2:3", "B2:4")
    git(repo, "switch", "-q", "work")
    assert notch(repo, "close", "B2", "--commit", f"shelf@{start}").returncode == 0
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{start}"]


def test_close_again_keeps_the_closing_and_needs_no_merge(repo):
    git(repo, "switch", "-q", "-c", "elsewhere")
    done = notch(repo, "close", "B1", "--again")
    assert done.returncode == 0, done.stderr
    shut = state(repo, "B1")["closed"]
    assert (shut["on"], shut["by"], shut["commits"]) == ("2026-11-18", "author", ["shelf@3f9c2ab"])


def off_main(root):
    """A branch cut from `main` after the merge that completed the card."""
    merged(root, "B2:3", "B2:4")
    fetched(root)
    git(root, "switch", "-q", "-c", "elsewhere")


def unfetched(root):
    branch(root, "work", "B2:3", "B2:4")
    git(root, "switch", "-q", "work")


def detached(root):
    fetched(root)
    branch(root, "work", "B2:3", "B2:4")
    git(root, "switch", "-q", "--detach", "work")


def dirty(root):
    merged(root, "B2:3", "B2:4")
    (root / "stray.txt").write_text("not committed\n", encoding="utf-8")


def squashed(root):
    branch(root, "work", "B2:3", "B2:4")
    git(root, "merge", "-q", "--squash", "work")
    git(root, "commit", "-q", "-m", "squash work")


def fast_forward(root):
    branch(root, "work", "B2:3", "B2:4")
    git(root, "merge", "-q", "--ff-only", "work")


def incomplete(root):
    merged(root, "B2:3")


def at_start(root):
    """The first commit completes the card: the walk stops at a commit with no parent to read."""
    for n in ("3", "4"):
        assert notch(root, "step", "B2", n).returncode == 0
    git(root, "add", "-A")
    git(root, "commit", "-q", "--amend", "--no-edit")


@pytest.mark.parametrize(("setup", "why"), [
    (off_main, "complete where"), (unfetched, "fetch first"), (detached, "detached"), (dirty, "changes"),
    (squashed, "not a merge"), (fast_forward, "not a merge"), (incomplete, "not ticked"), (at_start, "not a merge"),
], ids=["off main", "no origin/main", "a detached HEAD", "a dirty tree", "a squash", "a fast-forward",
        "a step not ticked", "the first commit"])
def test_close_refuses(repo, setup, why):
    setup(repo)
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and why in done.stderr, done.stderr
    assert "closed" not in state(repo, "B2")


def test_close_on_main_walks_its_first_parents(repo):
    """A branch cut before the merge that completed the card, merged after it and dated later, does not move it."""
    git(repo, "switch", "-q", "-c", "early", "main")
    (repo / "early.txt").write_text("early\n", encoding="utf-8")
    git(repo, "add", "-A")
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", "early"], check=True, capture_output=True,
                   env={**ENV, "GIT_COMMITTER_DATE": "2090-01-01 00:00:00 +0000"})
    git(repo, "switch", "-q", "main")
    merge = merged(repo, "B2:3", "B2:4")
    git(repo, "merge", "-q", "--no-ff", "-m", "merge early", "early")
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{merge}"]
