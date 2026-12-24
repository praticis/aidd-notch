"""The proofs of a closing, read in its commits by real gits: what each commit has to hold, and what a closing
again asks of them."""
import itertools
import subprocess

import pytest
from conftest import ENV, git, prove, put, state, swap
from two import API, BESIDE, close, committed, declare, quoted, refused, ticked

from aidd_notch import ops, repos
from aidd_notch.marks import mark

BOOKS, TERM = "docs/books.md", "The shelf"
LACKS = ["commit-without-proof", "commit-without-term"]


# What the work leaves on the disk, and the commit given for it; the proof is `docs/books.md`, or the one said.
def whole(root):
    return committed(root)


def before_the_file(root):
    (root / BOOKS).rename(root / "kept")
    commit = committed(root)
    (root / "kept").rename(root / BOOKS)
    committed(root)
    return commit


def before_the_term(root):
    swap(root, BOOKS, TERM, "A shelf")
    commit = committed(root)
    swap(root, BOOKS, "A shelf", TERM)
    committed(root)
    return commit


def not_added(root):
    """A file git ignores: the commit is the branch's last one, and has it not."""
    put(root, ".gitignore", "docs/\n")
    return committed(root)


def nested(root):
    """A git of its own in the folder, that `notch.toml` does not declare."""
    committed(root / "docs", {"books.md": f"{TERM}.\n"})
    return committed(root)


def filtered(root):
    """A `clean` filter drops the term: the disk has it, and the commit does not."""
    put(root, ".gitattributes", "docs/*.md filter=short\n")
    git(root, "init", "-q")
    git(root, "config", "filter.short.clean", f"sed 's/{TERM}/-/'")
    return committed(root)


def linked(target):
    def link(root):
        """The proof is a link in the root, whose git is the one around it."""
        put(root.parent, "outside.md", f"{TERM}.\n")
        put(root, "docs/other.md", f"{TERM}.\n")
        (root / BOOKS).unlink()
        (root / BOOKS).symlink_to(target)
        return committed(root.parent)
    return link


def linked_to_what_is_not_there(root):
    (root / BOOKS).unlink()
    (root / BOOKS).symlink_to("other.md")
    commit = committed(root)
    put(root, "docs/other.md", f"{TERM}.\n")
    return commit


def once_linked(target):
    def link(root):
        """The commit has a link, and the disk a file, since a tick would refuse the link."""
        commit = linked(target)(root)
        (root / BOOKS).unlink()
        put(root, BOOKS, f"{TERM}.\n")
        return commit
    return link


def a_folder(root):
    (root / BOOKS).unlink()
    put(root, f"{BOOKS}/a.md", f"{TERM}.\n")
    commit = committed(root)
    (root / BOOKS / "a.md").unlink()
    (root / BOOKS).rmdir()
    put(root, BOOKS, f"{TERM}.\n")
    return commit


def below(root):
    """The root is a folder of its git, as the examples are."""
    return committed(root.parent)


def not_in_it(root):
    """The root's folder is not in the commit at all."""
    commit = committed(root.parent, {"outside.md": f"{TERM}.\n"})
    committed(root.parent)
    return commit


def binary(root):
    (root / BOOKS).write_bytes(b"\xff\xfe\x00\n" * 9 + TERM.encode() + b"\n\x80")
    return committed(root)


def through_a_folder_that_is_a_link(target):
    def link(root):
        (root / "docs").rename(root / "texts")
        (root / "docs").symlink_to(target)
        return committed(root)
    return link


def replaced(root):
    """This clone alone puts a commit that has the file in the place of the one given."""
    commit = before_the_file(root)
    git(root, "replace", commit, "HEAD")
    return commit


HELD = [
    ("the whole work", whole, BOOKS, []), ("a commit before the file", before_the_file, BOOKS, LACKS),
    ("a commit before the term", before_the_term, BOOKS, LACKS[1:]), ("a file not added", not_added, BOOKS, LACKS),
    ("a file of a git inside", nested, BOOKS, LACKS), ("a term a filter drops", filtered, BOOKS, LACKS[1:]),
    ("a folder", a_folder, BOOKS, LACKS), ("a link that ends in the folder", linked("other.md"), BOOKS, []),
    ("a link written from its folder", linked("./other.md"), BOOKS, []),
    ("a link out of the project", once_linked("../../outside.md"), BOOKS, LACKS),
    ("a link out of the project, and back", linked("../../shelf/docs/other.md"), BOOKS, LACKS),
    ("a link to what the commit has not", linked_to_what_is_not_there, BOOKS, LACKS),
    ("a loop", once_linked("books.md"), BOOKS, LACKS),
    ("a link to a folder on the way", through_a_folder_that_is_a_link("texts"), BOOKS, []),
    ("a link to a folder, from its folder", through_a_folder_that_is_a_link("./texts"), BOOKS, []),
    ("a commit that this clone replaces", replaced, BOOKS, LACKS),
    ("a root below the top of its git", below, BOOKS, []), ("a root the commit has not", not_in_it, BOOKS, LACKS),
    ("a file that is no text", binary, BOOKS, []), ("a proof written loosely", whole, "./docs//books.md", []),
    ("a proof with a slash at its end", whole, "docs/books.md/.", []),
]


@pytest.mark.parametrize("work, proof, lacks", [case[1:] for case in HELD], ids=[case[0] for case in HELD])
@pytest.mark.parametrize("short", [False, True], ids=["", "by its short hash"])
def test_a_closing_commit_holds_the_proofs(project, capsys, work, proof, lacks, short):
    """The proof, and another beside it that the commit has, or has not when the root's folder is not in it: each one
    missing is said, and nothing of the other."""
    put(project, BOOKS, f"{TERM}.\n")
    good = "roadmap/base.toml"
    ticked(project, capsys, ["shelf"], ([proof, good], [TERM]))
    commit = work(project)
    commit = f"shelf@{commit[:9] if short else commit}"
    if not lacks:
        code, out = close(project, capsys, commit)
        assert code == 0 and state(project, "B3")["closed"]["commits"] == [commit], out
        return
    gone = [proof, good] if work is not_in_it else [proof] if "commit-without-proof" in lacks else []
    assert refused(project, [commit]) == [*(("commit-without-proof", commit, one) for one in gone),
                                          ("commit-without-term", commit, TERM)]


@pytest.fixture
def both(project, capsys):
    """B3 over two repositories, a term of its one step in each."""
    declare(project, BESIDE)
    put(project, BOOKS, f"{TERM}.\n")
    lib = committed(project.parent / "lib", {"src/api.py": API})
    ticked(project, capsys, ["shelf", "lib"], ([BOOKS, "lib:src/api.py"], [TERM, "def listed"]))
    return project, f"shelf@{committed(project)}", f"lib@{lib}"


def test_each_proof_is_read_in_the_commit_of_its_repository(both, capsys):
    root, own, lib = both
    where = root.parent / "lib"
    empty = f"lib@{committed(where, {'src/api.py': 'def shown():'})}"
    git(where, "rm", "-q", "src/api.py")
    gone = f"lib@{committed(where, {'src/more.py': API})}"
    put(where, "src/api.py", API)
    assert refused(root, [own, empty]) == [("commit-without-term", f"{own}, {empty}", "def listed")]
    assert refused(root, [gone, own]) == [("commit-without-proof", gone, "lib:src/api.py"),
                                          ("commit-without-term", f"{own}, {gone}", "def listed")]
    assert close(root, capsys, lib, own)[0] == 0 and ops.check(root)[1] == []


def by_hand(root, commits):
    """The record of a closing written by hand, or its commits changed so: no git was asked of it."""
    path, item = root / "state" / "B3.toml", ops.check(root)[0].items["B3"]
    ticks = path.read_text(encoding="utf-8").partition("\n[closed]")[0]
    path.write_text(f'{ticks}\n[closed]\non = "2026-12-01"\nby = "author"\nitem_mark = "{mark(item)}"\n'
                    f"commits = {quoted(commits)}\n", encoding="utf-8", newline="\n")


def test_a_closing_again_asks_the_commits(project, capsys, monkeypatch):
    """With one commit of the root's, left as it was, git is asked only for the steps written again: the others keep
    what the record said of them. Any other commit answers for each step."""
    put(project, BOOKS, f"{TERM}.\n")
    put(project, "docs/late.md", "Late.\n")
    ticked(project, capsys, ["shelf"], ([BOOKS], [TERM]), (["docs/late.md"], ["Late"]))
    (project / "docs" / "late.md").unlink()
    commit = committed(project)
    late = committed(project, {"docs/late.md": "Late.\n"})
    by_hand(project, [f"shelf@{commit}"])
    (project / BOOKS).unlink()
    (project / "docs" / "late.md").unlink()
    swap(project, "roadmap/base.toml", "with one document per reader", "with a document per reader")
    with monkeypatch.context() as patch:
        patch.setattr(repos, "git", lambda *args, **kwargs: pytest.fail("git was run"))
        code, out = close(project, capsys, again=True)
    assert code == 0, out
    swap(project, "cards/B3.toml", 'do = "Step 1."', 'do = "Step one."')
    assert close(project, capsys, again=True)[0] == 0 and ops.check(project)[1] == []
    whole, short = f"shelf@{commit}", f"shelf@{commit[:12]}"
    lacks = [("commit-without-proof", whole, "docs/late.md"), ("commit-without-term", whole, "Late")]
    assert refused(project, [short], again=True) == [(code, short, what) for code, _, what in lacks]
    swap(project, "cards/B3.toml", 'do = "Step 2."', 'do = "Step two."')
    assert refused(project, [], again=True) == lacks
    assert close(project, capsys, f"shelf@{late}", again=True)[0] == 0 and ops.check(project)[1] == []


def test_a_closing_again_in_a_shallow_clone_says_so(project, capsys):
    put(project, BOOKS, f"{TERM}.\n")
    ticked(project, capsys, ["shelf"], ([BOOKS], [TERM]))
    commit = committed(project)
    by_hand(project, [f"shelf@{commit}"])
    committed(project)
    git(project.parent, "clone", "-q", "--depth", "1", f"file://{project}", "clone")
    clone = project.parent / "clone"
    swap(clone, "cards/B3.toml", 'do = "Step 1."', 'do = "Step one."')
    assert refused(clone, [], again=True) == [("commit-shallow", f"shelf@{commit}", None)]


def test_a_closing_again_over_two_repositories_asks_both(both, capsys):
    """With no edit of a step and no commit given too, each proof is read again, in a repository on the disk; the commit
    of one with no proof in it is kept, and not asked for."""
    root, own, lib = both
    none = f"shelf@{'0' * 40}"
    by_hand(root, [none, lib])
    assert refused(root, [], again=True) == [("commit-missing", none, None)]
    by_hand(root, [own, lib])
    assert close(root, capsys, again=True)[0] == 0
    (root.parent / "lib").rename(root.parent / "away")
    assert refused(root, [], again=True) == [("commit-no-git", lib, str(root / "../lib"))]
    swap(root, "cards/B3.toml", ', "lib:src/api.py"]', "]")
    swap(root, "cards/B3.toml", ', "def listed"]', "]")
    assert close(root, capsys, again=True)[0] == 0 and ops.check(root)[1] == []
    assert state(root, "B3")["closed"]["commits"] == [own, lib]


def shown(root, place, commit, path, term):
    """Whether a commit has a proof with its term, by `git show` and nothing of the tool's."""
    done = subprocess.run(["git", "-C", str(root / place), "show", f"{commit}:./{path}"], env=ENV, capture_output=True)
    return done.returncode == 0 and term.encode() in done.stdout


def test_what_a_closing_again_records_git_shows(both, capsys):
    """Whatever changed since, in `notch.toml` or in the record: the folder a name has, the commit of each name, and
    whether the commits are kept or given. A closing is written when `git show` finds each proof, and only then."""
    root, own, lib = both
    where, held = root.parent / "lib", lib.partition("@")[2]
    lacks = committed(where, {"src/api.py": "def shown():\n"})
    git(root.parent, "clone", "-q", "lib", "fork")
    apart = committed(root.parent / "fork", {"src/api.py": API})
    early = committed(root, {BOOKS: "Nothing yet.\n"})
    by_hand(root, [own, lib])
    seen = set()
    commits = (held, lacks, apart), (own, f"shelf@{early}")
    cases = itertools.product(("../lib", "../fork"), *commits, (True, False), (1, -1))
    for place, theirs, mine, kept, order in cases:
        declare(root, {"shelf": ".", "lib": place})
        now = [mine, f"lib@{theirs}"][::order]
        by_hand(root, now if kept else [own, lib])
        fits = shown(root, ".", mine[6:], BOOKS, TERM) and shown(root, place, theirs, "src/api.py", "def listed")
        code, out = close(root, capsys, *([] if kept else now), again=True)
        assert (code == 0) == fits, (place, theirs, mine, kept, order, out)
        assert not fits or state(root, "B3")["closed"]["commits"] == now
        seen.add(fits)
    assert seen == {True, False}


def test_one_commit_kept_answers_only_for_the_root_s_repository(project, capsys):
    """The name of the root's repository given to another: the record is of one commit, left as it was, and the tree that
    answers for it is another, so its proofs are read."""
    put(project, BOOKS, f"{TERM}.\n")
    declare(project, {"shelf": "."})
    ticked(project, capsys, ["shelf"], ([BOOKS], [TERM]))
    commit = f"shelf@{committed(project.parent / 'lib', {'README': 'No books.'})}"
    committed(project)
    by_hand(project, [commit])
    assert close(project, capsys, again=True)[0] == 0
    declare(project, {"main": ".", "shelf": "../lib"})
    for name in ("B1", "B2"):
        swap(project, f"cards/{name}.toml", 'repos = ["shelf"]', 'repos = ["main"]')
    swap(project, "cards/B3.toml", f'"{BOOKS}"', f'"shelf:{BOOKS}"')
    assert [code for code, *_ in refused(project, [], again=True)] == LACKS


def test_one_commit_kept_of_another_repository_is_read_again(project, capsys):
    """The record is of one commit, left as it was, and not of the root's repository: which folder that one has is what
    `notch.toml` says today, so its proofs are read with no step written again."""
    declare(project, BESIDE)
    early, lib = (f"lib@{committed(project.parent / 'lib', {'src/api.py': text})}" for text in ("def shown():\n", API))
    ticked(project, capsys, ["lib"], (["lib:src/api.py"], ["def listed"]))
    by_hand(project, [lib])
    assert close(project, capsys, again=True)[0] == 0
    by_hand(project, [early])
    assert refused(project, [], again=True) == [("commit-without-term", early, "def listed")]
    by_hand(project, [lib])
    committed(project.parent / "fork", {"src/api.py": "Another repository.\n"})
    declare(project, {**BESIDE, "lib": "../fork"})
    assert refused(project, [], again=True) == [("commit-missing", lib, None)]


def test_a_card_of_two_closed_by_hand_is_settled_with_its_commits(both, capsys):
    """As a card of two repositories closed before the tool could: what no one asked is asked now."""
    root, own, lib = both
    early = f"lib@{committed(root.parent / 'lib', {'src/api.py': 'def shown():'})}"
    by_hand(root, [own, early])
    ops.render(root)
    assert ops.check(root)[1] == []
    assert refused(root, [], again=True) == [("commit-without-term", f"{own}, {early}", "def listed")]
    assert close(root, capsys, own, lib, again=True)[0] == 0 and ops.check(root)[1] == []


def test_the_way_to_move_a_proof(both, capsys):
    """A closed card whose proof was beside the root, `../lib/src/api.py`, before a proof could name its repository: the
    prefix, the repository in `repos`, and a commit of each, though the file changed since."""
    root, own, lib = both
    by_hand(root, [own])
    swap(root, "cards/B3.toml", '"lib:src/api.py"', '"../lib/src/api.py"')
    swap(root, "cards/B3.toml", 'repos = ["shelf", "lib"]', 'repos = ["shelf"]')
    assert close(root, capsys, own, lib, again=True)[0] == 2
    committed(root.parent / "lib", {"src/api.py": "def shown():\n"})
    swap(root, "cards/B3.toml", '"../lib/src/api.py"', '"lib:src/api.py"')
    swap(root, "cards/B3.toml", 'repos = ["shelf"]', 'repos = ["shelf", "lib"]')
    code, out = close(root, capsys, own, lib, again=True)
    assert code == 0 and ops.check(root)[1] == [], out


def test_a_repository_renamed_closes_again(project, capsys):
    """Each closed card names the commit it had by the new name, also when that commit, closed before the proofs were
    asked of it, lacks one: the same commit of the root's still says what it said."""
    put(project, BOOKS, f"{TERM}.\n")
    ticked(project, capsys, ["shelf"], ([BOOKS], [TERM]))
    prove(project, "B2", 3, 4)
    (project / BOOKS).unlink()
    commit = committed(project)
    by_hand(project, [f"shelf@{commit}"])
    declare(project, {"books": "."})
    for name in ("B1", "B2", "B3"):
        swap(project, f"cards/{name}.toml", 'repos = ["shelf"]', 'repos = ["books"]')
    ops.render(project)
    assert [(f.code, f.file) for f in ops.check(project)[1]] == [
        ("closing-commits", "state/B1.toml"), ("closing-commits", "state/B3.toml")]
    swap(project, "state/B1.toml", "shelf@3f9c2ab", f"shelf@{commit}")
    for name in ("B1", "B3"):
        code, out = close(project, capsys, f"books@{commit}", name=name, again=True)
        assert code == 0, out
    assert ops.check(project)[1] == []
