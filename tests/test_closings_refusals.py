"""Where `closings` has no answer it refuses, and never passes: a shallow clone, a git that cannot make the tree of a
merge, or does not answer, a range that is no `A..B`, a side that is no commit, a state that does not read at the head,
a `notch.toml` with a finding. And it writes nothing: no file, no ref and no object of the repository."""
import subprocess
import tempfile

import pytest
from closings_repo import (MOVES, after, answering, blob, close, files, head, late, merge, on, plant, put, refusal,  # noqa: F401
                        repo, said)
from conftest import ENV, ask, git

from aidd_notch import ops

UNJUDGED = "nothing is judged: "
NO_GIT = (f"{UNJUDGED}git gave no answer to `rev-parse`: git is missing, or the project is in no repository, or git refuses "
          "its folder, as one of another owner: `git status` there says which\n")


def test_a_shallow_clone_is_refused(repo, tmp_path, capsys):
    late(repo)
    assert ask(repo, capsys, "closings", "main..work")[0] == 1
    git(tmp_path, "clone", "-q", "--depth", "1", "--no-single-branch", f"file://{repo}", "shallow")
    git(tmp_path / "shallow", "branch", "main", "origin/main")
    code, out = ask(tmp_path / "shallow", capsys, "closings", "main..work")
    assert (code, out) == (2, f"{UNJUDGED}this clone is shallow, and hides the history a closing is judged by: fetch "
                              "all of it first\n")
    (repo / ".git" / "shallow").write_text(head(repo, "main") + "\n", encoding="utf-8")
    assert ask(repo, capsys, "closings", "main..work")[0] == 2


def test_a_git_that_cannot_make_the_tree_of_a_merge_is_refused(repo, monkeypatch):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    merge(repo)
    assert said(repo) == []
    answering(monkeypatch, "merge-tree", subprocess.CompletedProcess([], 129, b"", b"usage: git merge-tree"))
    assert refusal(repo) == f"{UNJUDGED}git gave no answer to `merge-tree`: a merge made again takes git 2.41 or " \
                            "newer, every object of its two sides, which a partial clone may lack, and no more than 10 seconds"


def test_a_tree_git_does_not_name_is_refused(repo, monkeypatch):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    sha = merge(repo)
    answering(monkeypatch, "merge-tree", "\0")
    assert refusal(repo) == f"{UNJUDGED}git gave no tree for the merge {sha[:7]}"


@pytest.mark.parametrize("verb", ["rev-parse", "ls-tree", "cat-file", "rev-list", "diff-tree", "merge-tree"])
@pytest.mark.parametrize("answer", [None, subprocess.CompletedProcess([], 128, b"", b"fatal: \xe9\n::error::x")])
def test_a_git_that_does_not_answer_is_a_refusal_whatever_it_is_asked(repo, monkeypatch, verb, answer):
    """Not run, past its time, or failed: each word the command asks git, with a closing, work after it and a merge
    to judge. Nothing git complained of is said."""
    late(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    merge(repo)
    assert len(said(repo)) == 1
    answering(monkeypatch, verb, answer)
    why = refusal(repo)
    assert why.startswith(UNJUDGED) and "error" not in why and "\n" not in why, why


def test_with_no_git_to_run_the_command_is_refused(repo, capsys, monkeypatch, tmp_path):
    late(repo)
    monkeypatch.setenv("PATH", str(tmp_path))
    assert ask(repo, capsys, "closings", "main..work") == (2, NO_GIT)


def test_a_folder_in_no_repository_is_refused(tmp_path, capsys):
    assert ask(tmp_path, capsys, "closings", "main..work") == (2, NO_GIT)


@pytest.mark.parametrize(("span", "says"), [
    ("work", "is no range `A..B`"), ("main...work", "is no range `A..B`"), ("main..", "is no range `A..B`"),
    ("..work", "is no range `A..B`"), ("..", "is no range `A..B`"), ("main..-work", "is no range `A..B`"),
    ("main..^work", "'^work' names no one commit"), ("main..nowhere", "'nowhere' names no one commit"),
    ("nowhere..work", "'nowhere' names no one commit"), ("main..work^{tree}", "'work^{tree}' names no one commit"),
    ("main..work..work", "'work..work' names no one commit"), ("main..work:src/a.py", "names no one commit"),
    ("main..wor\nk", "names no one commit")])
def test_a_range_is_two_commits_and_any_other_is_refused(repo, capsys, span, says):
    late(repo)
    code, out = ask(repo, capsys, "closings", span)
    assert code == 2 and out.startswith(UNJUDGED) and says in out and out.count("\n") == 1, out


def test_a_range_given_as_a_flag_is_no_range(repo, capsys):
    late(repo)
    assert ask(repo, capsys, "closings", "--all")[0] == 2 and ask(repo, capsys, "closings")[0] == 2


@pytest.mark.parametrize("text", ["[closed\n", "[closed]\ncommits = [" + "9" * 5000 + "]\n", "[closed]\nx = " + "[" * 3000])
def test_a_state_that_is_no_toml_at_the_head_is_refused(repo, capsys, text):
    put(repo, {"state/N7.toml": text}, "chore: break the state")
    code, out = ask(repo, capsys, "closings", "main..work")
    assert code == 2 and out.startswith(f"{UNJUDGED}the state of N7 at the range's head does not read, and could hide a "
                                        "closing ("), out
    assert "Traceback" not in out and out.count("\n") == 1, out


def test_a_state_that_is_no_text_at_the_head_is_refused(repo):
    done = subprocess.run(["git", "-C", str(repo), "hash-object", "-w", "--stdin"], input=b'a = "\xff"\n', env=ENV,
                          capture_output=True, check=True)
    git(repo, "update-index", "--add", "--cacheinfo", f"100644,{done.stdout.decode().strip()},state/N8.toml")
    git(repo, "commit", "-q", "-m", "chore: a state that is no text")
    assert "the state of N8 at the range's head does not read, and could hide a closing (" in refusal(repo)


def test_a_state_broken_at_the_base_too_is_not_the_ranges(repo):
    on(repo, "main", {"state/N3.toml": "[closed\n"}, "chore: break a state")
    merge(repo)
    close(repo)
    assert after(repo) == (1, 0, [])


def test_what_does_not_read_is_said_on_one_line(repo):
    plant(repo, b"state/N8.toml", '["\u00e9\\n"]\n["\u00e9\\n"]\n')
    git(repo, "commit", "-q", "-m", "chore: break a state")
    why = refusal(repo)
    assert "the state of N8 " in why and "twice" in why and "\n" not in why and why.isascii(), why


@pytest.mark.parametrize("name", ["state", "data"])
def test_a_state_folder_that_is_no_folder_at_the_head_is_refused(repo, name):
    """A link where the state's folder is, or on the way to it: the tool follows it on the disk, and git lists no
    state under it."""
    late(repo)
    put(repo, {"notch.toml": '[paths]\nstate = "data/state"\n' if name == "data" else "language = 'en'\n"}, "chore: settle")
    git(repo, "rm", "-r", "-q", "--cached", "--ignore-unmatch", name)
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob(repo, 'elsewhere')},{name}")
    git(repo, "commit", "-q", "-m", "chore: a link where a folder was")
    assert refusal(repo) == f"{UNJUDGED}the state's folder at the range's head is no folder, and could hide a closing"


def test_pages_that_are_a_link_at_the_head_hide_no_work(repo):
    """What is under the link is no page: a change there, and the link itself, come after the closing as any file."""
    close(repo)
    git(repo, "rm", "-r", "-q", "--cached", "pages")
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob(repo, 'elsewhere')},pages")
    git(repo, "commit", "-q", "-m", "chore: a link where a folder was")
    lines = said(repo)
    assert len(lines) == 1 and lines[0].endswith("changes 'pages'"), lines


@pytest.mark.parametrize(("text", "says"), [
    ("[paths\n", "notch.toml: is not valid TOML"), ("paths = 1\n", "notch.toml: `paths` is not of the expected kind"),
    ('[paths]\nstate = "../out"\n', "notch.toml: [paths]: `state` does not have the form"),
    ("moved = true\n", "notch.toml: unknown key `moved`")])
def test_a_notch_toml_with_a_finding_is_refused(repo, capsys, text, says):
    late(repo)
    (repo / "notch.toml").write_text(text, encoding="utf-8")
    assert ask(repo, capsys, "closings", "main..work")[0] == 1, "the disk's is not the one a range has"
    put(repo, {}, "chore: break the settings")
    code, out = ask(repo, capsys, "closings", "main..work")
    assert code == 2 and out.startswith(f"{UNJUDGED}`notch.toml` at the range's head does not read, or is not in shape, "
                                        "and says where the state is:\n- " + says), out


@pytest.mark.parametrize("name", ["notch.toml", "notch.toml/a.md"])
def test_a_notch_toml_git_does_not_give_is_refused(repo, monkeypatch, name):
    """Git does not answer, or the name is a folder's."""
    late(repo)
    put(repo, {name: ""}, "chore: settle")
    if name == "notch.toml":
        answering(monkeypatch, "cat-file", None)
    assert refusal(repo) == f"{UNJUDGED}`notch.toml` at the range's head does not read, or is not in shape, and says where the " \
                            "state is"


def test_a_notch_toml_broken_at_the_base_is_no_refusal_of_what_mends_it(repo):
    on(repo, "main", {"notch.toml": "[paths\n"}, "chore: break the settings")
    merge(repo)
    put(repo, {"notch.toml": "language = 'en'\n"}, "fix: mend them")
    close(repo)
    assert after(repo) == (1, 0, [])
    late = put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    assert len(said(repo)) == 1 and late[:7] in said(repo)[0]


def test_a_git_that_cannot_take_the_attributes_of_a_commit_makes_no_merge_without_them(repo, monkeypatch):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    merge(repo)
    real = subprocess.run

    def old(words, *args, **how):
        if any(b"--attr-source" in (word if isinstance(word, bytes) else word.encode()) for word in words):
            return subprocess.CompletedProcess(words, 129, b"", b"unknown option: --attr-source")
        return real(words, *args, **how)
    monkeypatch.setattr(subprocess, "run", old)
    assert refusal(repo).endswith("which a partial clone may lack, and no more than 10 seconds")


def test_a_partial_clone_that_lacks_a_state_is_refused(repo, tmp_path, capsys):
    late(repo)
    git(repo, "config", "uploadpack.allowFilter", "true")
    git(tmp_path, "clone", "-q", "--no-checkout", "--filter=blob:none", "--branch", "work", f"file://{repo}", "partial")
    code, out = ask(tmp_path / "partial", capsys, "closings", "origin/main..HEAD")
    assert code == 2 and out == f"{UNJUDGED}git did not give each state of the range: a partial clone may lack them\n", out


def test_a_temporary_folder_inside_the_project_or_none_is_a_refusal(repo, monkeypatch, capsys):
    late(repo)
    monkeypatch.setattr(tempfile, "tempdir", str(repo / "src"))
    before = files(repo)
    assert "inside the project" in refusal(repo) and files(repo) == before
    monkeypatch.setattr(tempfile, "tempdir", str(repo.parent / "nowhere"))
    assert ask(repo, capsys, "closings", "main..work")[0] == 2


def test_nothing_is_written(repo, monkeypatch, tmp_path):
    """Not a file, a ref or an object of the repository, whatever is found: the three objects of a merge git leaves
    unmerged go to a folder apart, which is gone when the command ends."""
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves, elsewhere")
    merge(repo)
    on(repo, "main", MOVES, "feat: main moves, on the same line")
    merge(repo, resolved={"src/a.py": "a = 2 + 3\n"})
    git(repo, "gc", "-q", "--prune=now")
    before, refs, apart = files(repo), git(repo, "for-each-ref"), []
    (tmp_path / "apart").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "apart"))
    real = ops.judge

    def judge(root, folder, *rest):
        made = len([path for path in folder.rglob("*") if path.is_file()])
        try:
            return real(root, folder, *rest)
        finally:
            apart.append(len([path for path in folder.rglob("*") if path.is_file()]) - made)
    monkeypatch.setattr(ops, "judge", judge)
    assert len(said(repo)) == 1 and apart == [3]
    assert files(repo) == before and git(repo, "for-each-ref") == refs and not list((tmp_path / "apart").iterdir())


def test_nothing_is_written_when_the_command_is_refused(repo, monkeypatch, tmp_path):
    close(repo)
    on(repo, "main", MOVES, "feat: main moves, on the same line")
    merge(repo, resolved={"src/a.py": "a = 2 + 3\n"})
    put(repo, {"state/N8.toml": "[closed\n"}, "chore: break a state")
    before = files(repo)
    (tmp_path / "apart").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(tmp_path / "apart"))
    assert refusal(repo) and files(repo) == before and not list((tmp_path / "apart").iterdir())
