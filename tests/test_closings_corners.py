"""What follows a closing, and the closing itself, where a repository is less plain: a project below the top of its git
with files beside its folders, a merge of three, a mode or a link changed, a states' folder that moves, hashes of another
kind, a clone that lacks a side, a clock that was behind. Each is judged as the plain case is."""
import pytest
from closings_repo import (AFTER, AT, MOVES, STATE, after, answering, begun, blob, close, closed, files,  # noqa: F401
                        head, landed, merge, on, put, refusal, reopen, repo, said)
from conftest import ENV, git


def behind(monkeypatch):
    """The commits that follow are made by a machine whose clock is years behind."""
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setitem(ENV, name, "2001-01-01T00:00:00 +0000")


def test_a_clock_that_was_behind_loses_no_commit_and_blames_none_of_the_bases(repo, monkeypatch):
    """Git leaves out what a commit reaches by the commits' dates, a few at a time: the pages are as many as it takes
    to stop before the commit the closing names."""
    named = head(repo)
    behind(monkeypatch)
    close(repo)
    for n in range(8):
        put(repo, {"pages/P.md": f"{n}\n"}, "chore: draw it again")
    assert after(repo) == (1, 0, [])
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--ff-only", named)
    for n in range(8):
        put(repo, {"src/b.py": f"b = {n}\n"}, "feat: main moves")
    git(repo, "switch", "-q", "work")
    assert after(repo) == (1, 0, [])
    sha = put(repo, MOVES, "fix: one more thing")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes 'src/a.py'"]


def test_a_closing_of_a_base_whose_clock_was_behind_is_not_the_ranges(repo, monkeypatch):
    close(repo)
    git(repo, "branch", "-f", "main", "work")
    behind(monkeypatch)
    for n in range(8):
        on(repo, "main", {"src/b.py": f"b = {n}\n"}, "feat: main moves")
    put(repo, MOVES, "feat: more work")
    assert after(repo) == (0, 0, [])
