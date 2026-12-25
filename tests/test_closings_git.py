"""What git shows of a closing and of what may follow it, in the repository the tests of `closings` build: the facts the
command stands on, each asked of git alone."""
import subprocess

from closings_repo import MOVES, close, closed, files, head, landed, late, merge, on, put, repo  # noqa: F401
from conftest import ENV, git

from aidd_notch import repos

ELSEWHERE = {"src/b.py": "b = 2\n"}


def made(root, sha):
    """Of a merge: its second parent, git's exit for the tree it makes alone of the two, the files it leaves unmerged,
    and the files in which the merge differs from that tree."""
    first, second = git(root, "rev-list", "--parents", "-n", "1", sha).split()[1:]
    done = subprocess.run(["git", "-C", str(root), "merge-tree", "--write-tree", "--name-only", "--no-messages",
                           first, second], env=ENV, capture_output=True, text=True)
    tree, *unmerged = done.stdout.split()
    return second, done.returncode, unmerged, git(root, "diff", "--name-only", tree, sha).split()


def test_git_tells_a_clean_merge_from_one_resolved_by_hand(repo):
    close(repo)
    moved = on(repo, "main", ELSEWHERE, "feat: main moves, elsewhere")
    assert made(repo, merge(repo)) == (moved, 0, [], [])
    moved = on(repo, "main", MOVES, "feat: main moves, on the same line")
    assert made(repo, merge(repo, resolved={"src/a.py": "a = 23\n"})) == (moved, 1, ["src/a.py"], ["src/a.py"])


def test_git_settles_a_merge_as_it_is_told_and_still_makes_another_alone(repo):
    close(repo)
    moved = on(repo, "main", MOVES, "feat: main moves, on the same line")
    assert made(repo, merge(repo, "-Xours")) == (moved, 1, ["src/a.py"], ["src/a.py"])


def test_a_merge_amended_is_not_the_tree_git_makes(repo):
    close(repo)
    moved = on(repo, "main", ELSEWHERE, "feat: main moves, elsewhere")
    merge(repo)
    (repo / "src" / "c.py").write_text("c = 1\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "--amend", "--no-edit")
    assert made(repo, head(repo)) == (moved, 0, [], ["src/c.py"])


def test_a_merge_of_another_branch_has_a_second_parent_the_base_lacks(repo):
    close(repo)
    git(repo, "switch", "-q", "-c", "other", "main")
    put(repo, {"src/z.py": "z = 1\n"}, "feat: another branch")
    git(repo, "switch", "-q", "work")
    second = made(repo, merge(repo, other="other"))[0]
    held = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", second, "main"], env=ENV)
    assert held.returncode == 1 and second == head(repo, "other")


def test_a_rebase_leaves_the_head_without_the_commit_named(repo):
    named = head(repo)
    close(repo)
    on(repo, "main", ELSEWHERE, "feat: main moves, elsewhere")
    git(repo, "rebase", "-q", "main")
    held = subprocess.run(["git", "-C", str(repo), "merge-base", "--is-ancestor", named, "work"], env=ENV)
    assert held.returncode == 1 and named in (repo / "state" / "N7.toml").read_text(encoding="utf-8")


def test_a_closing_written_again_is_written_over_one_its_parent_held(repo):
    work = late(repo)
    close(repo, sha=work)
    wrote = git(repo, "rev-list", "-n", "1", "work", "--", "state/N7.toml").strip()
    assert wrote == head(repo) and "[closed]" in git(repo, "show", f"{wrote}^:state/N7.toml")
    assert "[closed]" not in git(repo, "show", f"{wrote}~3:state/N7.toml")


def test_a_closing_apart_changes_only_a_state_and_the_pages(repo):
    early = landed(repo)
    close(repo, sha=early)
    assert git(repo, "diff", "--name-only", early, "work").split() == ["pages/P.md", "state/N7.toml"]


def test_git_writes_the_tree_of_a_merge_in_a_folder_apart(repo, tmp_path):
    """A merge git leaves unmerged is a tree it has to write, of three objects: in the repository it is asked in, which
    for the command is a bare one apart that reads the project's objects."""
    close(repo)
    on(repo, "main", MOVES, "feat: main moves, on the same line")
    first, second = head(repo), head(repo, "main")
    objects = files(repo / ".git" / "objects")
    apart = tmp_path / "apart"
    apart.mkdir()
    store = repos.aside(repo, apart)
    (apart / "objects" / "info" / "alternates").write_text(f"{store}\n", encoding="utf-8")
    before = files(apart)
    assert repos.git(apart, "merge-tree", "--write-tree", first, second, apart=first).returncode == 1
    assert len(files(apart)) == len(before) + 3 and files(repo / ".git" / "objects") == objects
    assert repos.git(repo, "merge-tree", "--write-tree", first, second).returncode == 1
    assert len(files(repo / ".git" / "objects")) == len(objects) + 3


def test_the_roots_git_lacks_a_commit_of_another_repository(repo, tmp_path):
    lib = tmp_path / "lib"
    lib.mkdir()
    git(lib, "init", "-q", "-b", "main")
    other = put(lib, {"l.py": "l = 1\n"}, "feat: a library")
    assert subprocess.run(["git", "-C", str(repo), "cat-file", "-e", other], env=ENV, capture_output=True).returncode
    assert git(lib, "cat-file", "-t", other).strip() == "commit"


def test_a_shallow_clone_says_so_and_lacks_the_commit_named(repo, tmp_path):
    named = head(repo)
    close(repo)
    git(tmp_path, "clone", "-q", "--depth", "1", "--branch", "work", f"file://{repo}", "shallow")
    assert git(tmp_path / "shallow", "rev-parse", "--is-shallow-repository").strip() == "true"
    assert git(repo, "rev-parse", "--is-shallow-repository").strip() == "false"
    lacks = subprocess.run(["git", "-C", str(tmp_path / "shallow"), "cat-file", "-e", named], env=ENV, capture_output=True)
    assert lacks.returncode and closed(named) == (tmp_path / "shallow" / "state" / "N7.toml").read_text(encoding="utf-8")
