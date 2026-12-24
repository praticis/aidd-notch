"""The commit of a closing whose files git lists and does not give, as in a partial clone, or once an object is lost: it
is not said to lack a proof, nor taken as holding it."""
import subprocess

import pytest
from conftest import git, put
from two import close, committed, refused, ticked

from aidd_notch import repos

BOOKS, TERM = "docs/books.md", "The shelf"


def partial(root, *args):
    """The root's git and the one it was cloned from, with none of the files of an older commit."""
    first = committed(root)
    for text in ("later", TERM):
        put(root, BOOKS, f"{text}.\n")
        committed(root)
    origin = root.parent / "origin"
    git(root.parent, "clone", "-q", "--bare", str(root), str(origin))
    git(origin, "config", "uploadpack.allowFilter", "true")
    git(origin, "config", "uploadpack.allowAnySHA1InWant", "true")
    git(root.parent, "clone", "-q", "--no-checkout", *args, f"file://{origin}", "clone")
    subprocess.run(["rm", "-rf", str(root / ".git")], check=True)
    (root.parent / "clone" / ".git").rename(root / ".git")
    git(root, "reset", "-q", "HEAD~1", "--", ".")
    return first, origin


@pytest.mark.parametrize("left", ["--filter=blob:none", "--filter=tree:0"])
@pytest.mark.parametrize("way", ["no origin", "no fetch"])
def test_a_partial_clone_with_no_origin_says_so(project, capsys, monkeypatch, left, way):
    """Git gives the commit and not its files: neither a pass nor "it has it not"; and once they come, it closes."""
    put(project, BOOKS, f"{TERM}, at first.\n")
    ticked(project, capsys, ["shelf"], ([BOOKS], [TERM]))
    first, origin = partial(project, left)
    if way == "no fetch":
        monkeypatch.setenv("GIT_NO_LAZY_FETCH", "1")
    else:
        origin.rename(origin.with_name("away"))
    assert refused(project, [f"shelf@{first}"]) == [("commit-unread", f"shelf@{first}", None)]
    if way == "no fetch":
        monkeypatch.delenv("GIT_NO_LAZY_FETCH")
    else:
        origin.with_name("away").rename(origin)
    code, out = close(project, capsys, f"shelf@{first}")
    assert code == 0, out


@pytest.mark.parametrize("last", ["ls-tree", "--batch"], ids=["with what it lists", "with a file"])
def test_a_git_that_stops_answering_leaves_the_commit_unread(project, capsys, monkeypatch, last):
    """Git is past its time, or gone, after it said that the commit is there."""
    put(project, BOOKS, f"{TERM}.\n")
    ticked(project, capsys, ["shelf"], ([BOOKS], [TERM]))
    commit, asked = f"shelf@{committed(project)}", repos.git
    monkeypatch.setattr(repos, "git", lambda where, *args, **given: None if last in args else asked(where, *args, **given))
    assert refused(project, [commit]) == [("commit-unread", commit, None)]


@pytest.mark.parametrize("proof, lost, code", [
    (BOOKS, BOOKS, "commit-unread"), ("texts/books.md", BOOKS, "commit-unread"), ("docs/link.md", BOOKS, "commit-unread"),
    ("docs/link.md", "docs/link.md", "commit-unread"), ("texts/books.md", "texts", "commit-unread"),
    (BOOKS, "docs/never.md", None), ("docs/new.md", BOOKS, "commit-without-proof"),
    ("texts/new.md", BOOKS, "commit-without-proof")],
    ids=["a file", "a file by a folder that is a link", "a file by a link", "a link", "a link on the way",
         "the file beside it", "a file it never had", "a file it never had, by a link"])
def test_a_file_whose_object_is_lost_is_not_said_missing(project, capsys, proof, lost, code):
    """A commit lists what it has: a file git lists and does not give is unread, and one it does not list is missing."""
    put(project, BOOKS, f"{TERM}.\n")
    put(project, "docs/never.md", "Another.\n")
    (project / "docs" / "link.md").symlink_to("books.md")
    (project / "texts").symlink_to("docs")
    commit = committed(project)
    put(project, "docs/new.md", f"{TERM}.\n")
    ticked(project, capsys, ["shelf"], ([proof], [TERM]))
    blob = git(project, "rev-parse", f"{commit}:{lost}").strip()
    (project / ".git" / "objects" / blob[:2] / blob[2:]).unlink()
    if code is None:
        assert close(project, capsys, f"shelf@{commit}")[0] == 0
    else:
        assert refused(project, [f"shelf@{commit}"])[0][0] == code
