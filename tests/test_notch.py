"""The launcher `notch`, on a copy of the example in a git repository of its own: what it fills in, and what it refuses.

Git runs with no global or system configuration and a fixed author, so the tests pass on a machine with no identity and
never ask to sign a commit."""
import os
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "examples" / "shelf"
WHO = {"NAME": "A tester", "EMAIL": "tester@example.com"}
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
       **{f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in WHO.items()}}


def git(root: Path, *args: str) -> str:
    return subprocess.run(["git", "-C", str(root), *args], env=ENV, check=True, capture_output=True, text=True).stdout


def notch(root: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run([sys.executable, str(root / "notch"), *args], env=ENV, capture_output=True, text=True)


def state(root: Path, name: str) -> dict:
    path = root / "state" / f"{name}.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


@pytest.fixture
def repo(tmp_path):
    root = shutil.copytree(EXAMPLE, tmp_path / "shelf")
    shutil.copy(ROOT / "notch", root / "notch")
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    return root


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
    merged(root, "B2:3", "B2:4")
    git(root, "switch", "-q", "-c", "elsewhere")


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
    (off_main, "`main`"), (dirty, "changes"), (squashed, "not a merge"), (fast_forward, "not a merge"),
    (incomplete, "not ticked"), (at_start, "not a merge"),
], ids=["off main", "a dirty tree", "a squash", "a fast-forward", "a step not ticked", "the first commit"])
def test_close_refuses(repo, setup, why):
    setup(repo)
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and why in done.stderr, done.stderr
    assert "closed" not in state(repo, "B2")
