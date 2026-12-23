"""The launcher `notch` when a merge of `main` conflicts in code on a branch whose item is closed: the closing taken out,
the merge made again, and a first close, as `AGENTS.md` asks."""
from subprocess import CalledProcessError

import pytest
from conftest import git, notch, state
from test_notch import branch, fetched
from test_notch_fixes import fix_after_closing
from test_notch_routes import commit, reopen

CODE = "src/books/model.py"


def first_line(root, line):
    commit(root, CODE, line + (root / CODE).read_text(encoding="utf-8"), "work")


def on_its_branch(root):
    branch(root, "work", "B2:3", "B2:4")
    git(root, "switch", "-q", "work")
    fetched(root)


@pytest.mark.parametrize("dropped", [False, True], ids=["resolved", "a proof's term dropped"])
@pytest.mark.parametrize("setup", [on_its_branch, fix_after_closing], ids=["the item's branch", "a fix's branch"])
def test_a_conflict_after_the_closing_takes_the_closing_out(repo, setup, dropped):
    setup(repo)
    here = git(repo, "branch", "--show-current").strip()
    first_line(repo, "# the branch\n")
    assert notch(repo, "close", "B2").returncode == 0
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "close B2")
    git(repo, "switch", "-q", "main")
    first_line(repo, "# main\n")
    fetched(repo)
    git(repo, "switch", "-q", here)
    reopen(repo)
    with pytest.raises(CalledProcessError):
        git(repo, "merge", "-q", "--no-edit", "origin/main")
    text = (repo / CODE).read_text(encoding="utf-8").splitlines(keepends=True)
    both = "".join(line for line in text if line[:7] not in ("<<<<<<<", "=======", ">>>>>>>"))
    commit(repo, CODE, both.replace("class Book", "class Other") if dropped else both, "merge main")
    head = git(repo, "rev-parse", "HEAD").strip()
    done = notch(repo, "close", "B2")
    if dropped:
        assert done.returncode == 2 and "step 1: no proof holds `class Book`" in done.stderr, done.stderr
    else:
        assert done.returncode == 0, done.stderr
        assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{head}"]
