"""The commits of a closing: one of each repository of the card, by the data, and each found by the git of its own
repository, never by the one around it."""
import os
import subprocess

import pytest
from conftest import ask, git, put, state, swap, written
from two import API, BESIDE, carded, close, committed, declare, refused, ticked

from aidd_notch import ops, repos

NOT_EACH = "has not one commit of each repository of the card (shelf, lib): give a `--commit` for each"


def done(root, capsys, repos, *steps):
    """B3 with each step given ticked, and the root committed: its hash."""
    put(root, "docs/books.md", "The shelf.\n")
    ticked(root, capsys, repos, *steps)
    return committed(root)


@pytest.fixture
def both(project, capsys):
    """The example with a repository beside it, and B3 done over the two: the hash of each."""
    declare(project, BESIDE)
    lib = committed(project.parent / "lib", {"src/api.py": API})
    steps = (["docs/books.md"], []), (["lib:src/api.py"], ["def listed"])
    return project, done(project, capsys, ["shelf", "lib"], *steps), lib


def codes(root):
    return [(f.code, f.file) for f in ops.check(root)[1]]


def test_a_closing_has_a_commit_of_each_repository(both, capsys):
    """In the command, and in a record written by hand, which `check` judges."""
    root, own, lib = both
    given = {"shelf": f"shelf@{own}", "lib": f"lib@{lib}"}
    kept = written(root)
    for names in (["shelf"], ["lib"], ["shelf", "lib", "shelf"], ["lib", "lib"]):
        code, out = close(root, capsys, *(given[name] for name in names))
        assert code == 2 and f"state/B3.toml: B3: {NOT_EACH}" in out and written(root) == kept, out
    code, out = close(root, capsys, given["shelf"], f"site@{lib}")
    assert code == 2 and f"- site@{lib}: not this card's repository (shelf, lib)" in out, out
    assert close(root, capsys, given["lib"], given["shelf"])[0] == 0 and ops.check(root)[1] == []
    assert state(root, "B3")["closed"]["commits"] == [given["lib"], given["shelf"]]
    shut = f'commits = ["{given["lib"]}", "{given["shelf"]}"]'
    for names in (["shelf"], ["shelf", "lib", "lib"], ["shelf", "site"]):
        by_hand = "commits = [" + ", ".join(f'"{name}@1234567"' for name in names) + "]"
        swap(root, "state/B3.toml", shut, by_hand)
        ask(root, capsys, "render")
        assert codes(root) == [("closing-commits", "state/B3.toml")]
        code, out = close(root, capsys, again=True)
        assert code == 2 and NOT_EACH in out, out
        code, out = close(root, capsys, given["shelf"], again=True)
        assert code == 2 and NOT_EACH in out, out
        assert close(root, capsys, given["lib"], given["shelf"], again=True)[0] == 0 and ops.check(root)[1] == []


def test_a_term_is_asked_of_the_proofs_of_its_own_step(both, capsys):
    """One that only the proof of another step holds, in its commit, is missing."""
    root, _, lib = both
    where, own = root.parent / "lib", f"shelf@{committed(root, {'docs/books.md': API})}"
    without = f"lib@{committed(where, {'src/api.py': 'def shown():'})}"
    put(where, "src/api.py", API)
    assert refused(root, [own, without]) == [("commit-without-term", without, "def listed")]
    assert close(root, capsys, own, f"lib@{lib}")[0] == 0


@pytest.mark.parametrize("end, start", [("def lis", "ted():"), ("def", "listed():")], ids=["in a word", "at a space"])
def test_a_term_cut_between_two_proofs_of_a_commit_is_missing(project, capsys, end, start):
    """The end of a file and the start of the next make no term."""
    cut = f"shelf@{committed(project, {'docs/a.md': end, 'docs/b.md': start})}"
    put(project, "docs/a.md", API)
    ticked(project, capsys, ["shelf"], (["docs/a.md", "docs/b.md"], ["def listed"]))
    assert refused(project, [cut]) == [("commit-without-term", cut, "def listed")]


def test_a_repository_the_card_names_twice_asks_one_commit(project, capsys):
    own = done(project, capsys, ["shelf", "shelf"], (["docs/books.md"], []))
    assert close(project, capsys, f"shelf@{own}")[0] == 0 and ops.check(project)[1] == []


def test_a_card_that_grows_a_repository_asks_a_commit_of_it(both, capsys):
    root, own, lib = both
    carded(root, ["shelf"], (["docs/books.md"], []))
    assert ask(root, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    assert close(root, capsys, f"shelf@{own}")[0] == 0 and ops.check(root)[1] == []
    swap(root, "cards/B3.toml", 'repos = ["shelf"]', 'repos = ["shelf", "lib"]')
    ask(root, capsys, "render")
    assert codes(root) == [("closing-commits", "state/B3.toml")]
    for commits in ([], [f"lib@{lib}"]):
        code, out = close(root, capsys, *commits, again=True)
        assert code == 2 and NOT_EACH in out, out
    assert close(root, capsys, f"shelf@{own}", f"lib@{lib}", again=True)[0] == 0 and ops.check(root)[1] == []


def test_a_card_of_two_repositories_asks_that_each_be_declared(both, capsys):
    """With no `[[repo]]`, only the root's is known, and the commit of another would be asked of it."""
    root, own, lib = both
    carded(root, ["shelf", "lib"], (["docs/books.md"], []))
    assert ask(root, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    put(root, "notch.toml", "")
    line = "its repository cannot be reached: declare each repository of the card in `notch.toml`"
    code, out = close(root, capsys, f"shelf@{own}", f"lib@{lib}")
    assert code == 2 and out.splitlines()[1:] == [f"- shelf@{own}: {line}", f"- lib@{lib}: {line}"], out
    code, out = close(root, capsys, f"shelf@{own}", f"site@{lib}")
    assert code == 2 and out.splitlines()[1:] == [f"- site@{lib}: not this card's repository (shelf, lib)"], out
    declare(root, BESIDE)
    assert close(root, capsys, f"shelf@{own}", f"lib@{lib}")[0] == 0
    put(root, "notch.toml", "")
    code, out = close(root, capsys, again=True)
    assert code == 2 and out.splitlines()[1:] == [f"- shelf@{own}: {line}", f"- lib@{lib}: {line}"], out


# Where the second repository is, the commit given of it, and why it is refused: none when it is found.
def beside(root):
    return "../lib", committed(root.parent / "lib", {"src/api.py": API}), None


def inside(root):
    return "sub", committed(root / "sub", {"src/api.py": API}), None


def around(root):
    return "..", committed(root.parent, {"src/api.py": API}), None


def worktree(root):
    commit = committed(root.parent / "main", {"src/api.py": API})
    git(root.parent / "main", "worktree", "add", "-q", "--detach", "../lib")
    return "../lib", commit, None


def submodule(root):
    commit = committed(root.parent / "source", {"src/api.py": API})
    git(root, "-c", "protocol.file.allow=always", "submodule", "--quiet", "add", str(root.parent / "source"), "sub")
    return "sub", commit, None


def submodule_not_begun(root):
    """The root's git would answer in its folder, and it holds the commit given."""
    submodule(root)
    git(root, "submodule", "--quiet", "deinit", "-f", "sub")
    return "sub", git(root, "rev-parse", "HEAD").strip(), "commit-no-git"


def folder(root):
    """A folder of the git around, which holds the commit given."""
    return "../lib", committed(root.parent, {"lib/src/api.py": API}), "commit-no-git"


def hollow(root):
    given = folder(root)
    (root.parent / "lib" / ".git").mkdir()
    return given


def absent(root):
    return "../lib", git(root, "rev-parse", "HEAD").strip(), "commit-no-git"


def other(root):
    beside(root)
    return "../lib", git(root, "rev-parse", "HEAD").strip(), "commit-missing"


def shallow(root):
    first = committed(root.parent / "source", {"src/api.py": API})
    committed(root.parent / "source")
    git(root.parent, "clone", "-q", "--depth", "1", f"file://{root.parent / 'source'}", "lib")
    return "../lib", first, "commit-shallow"


def branch(root):
    """A branch with the start of the hash for its name, on another commit."""
    place, commit, _ = beside(root)
    committed(root.parent / "lib")
    git(root.parent / "lib", "branch", commit[:7])
    return place, commit[:7], "commit-ambiguous"


def tag(root):
    """A tag with a message is an object of its own, and has the start of the hash for its name."""
    place, commit, _ = beside(root)
    git(root.parent / "lib", "tag", "-a", "-m", "a release", commit[:7], commit)
    return place, commit[:7], "commit-ambiguous"


def whole(root):
    place, _, _ = branch(root)
    return place, git(root.parent / "lib", "rev-parse", "HEAD~1").strip(), None


PLACES = [beside, inside, around, worktree, submodule, submodule_not_begun, folder, hollow, absent, other, shallow, branch,
          tag, whole]


@pytest.mark.parametrize("made", PLACES, ids=[made.__name__ for made in PLACES])
@pytest.mark.parametrize("hooked", [False, True], ids=["", "in a hook"])
def test_each_commit_is_asked_of_its_own_git(project, capsys, monkeypatch, made, hooked):
    """The git around a folder never answers for it, nor does the one that a hook names."""
    committed(project)
    place, commit, code = made(project)
    declare(project, {"shelf": ".", "lib": place})
    own = done(project, capsys, ["shelf", "lib"], (["docs/books.md"], []))
    if hooked:
        monkeypatch.setenv("GIT_DIR", str(project / ".git"))
        monkeypatch.setenv("GIT_WORK_TREE", str(project))
    kept = written(project)
    if code is None:
        said, out = close(project, capsys, f"shelf@{own}", f"lib@{commit}")
        assert said == 0 and state(project, "B3")["closed"]["commits"] == [f"shelf@{own}", f"lib@{commit}"], out
        return
    with pytest.raises(ops.Refused) as refusal:
        ops.close(project, "B3", "author", None, [f"shelf@{own}", f"lib@{commit}"])
    assert [(f.code, f.params["commit"]) for f in refusal.value.found] == [(code, f"lib@{commit}")]
    assert code != "commit-no-git" or refusal.value.found[0].params["path"] == os.path.join(project, place)
    assert written(project) == kept


@pytest.mark.parametrize("name, held", [("GIT_COMMON_DIR", ""), ("GIT_OBJECT_DIRECTORY", "objects"),
                                        ("GIT_ALTERNATE_OBJECT_DIRECTORIES", "objects")])
def test_no_variable_lends_a_closing_the_commit_of_another_git(project, capsys, monkeypatch, name, held):
    """The other one has the proof too: only its commit is not the project's."""
    done(project, capsys, ["shelf"], (["docs/books.md"], []))
    lent = f"shelf@{committed(project.parent / 'other', {'docs/books.md': 'The shelf.'})}"
    monkeypatch.setenv(name, str(project.parent / "other" / ".git" / held))
    assert refused(project, [lent]) == [("commit-missing", lent, None)]


def test_git_is_waited_for_10_seconds(project, monkeypatch):
    """Past them it gave no answer, and a command that asked it goes on, or says so: `docs/state.md` promises it."""
    waited = []

    def slow(*args, timeout, **kwargs):
        waited.append(timeout)
        raise subprocess.TimeoutExpired("git", timeout)
    monkeypatch.setattr(repos.subprocess, "run", slow)
    assert repos.git(project, "status") is None and waited == [10]
