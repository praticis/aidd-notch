"""A git repository of real merges for the command that says what follows a closing: a `main` with a roadmap, a page and
two files of code, and an item's branch `work` with its work and its state. The closing is written as the tool writes
it, so that a test fixes which commit it names; the command is asked of the range `main..work`."""
import subprocess

import pytest
from conftest import ENV, git
from pr_repo import ROADMAP

from aidd_notch import ops, repos
from aidd_notch.findings import say

STATE = '[done]\n1 = {{ on = "2026-12-01", by = "agent", mark = "00000000" }}\n{closing}'
CLOSING = '\n[closed]\non = "2026-12-02"\nby = "author"\nitem_mark = "{mark}"\ncommits = ["repo@{sha}"]\n'
PULL = "Merge pull request #1 from x/work"
MOVES = {"src/a.py": "a = 3\n"}
AT = "state/N7.toml: closed: "
AFTER = AT + "after the commit it names, "


def put(root, files, message):
    """A commit of the files given, each a path and its text, on the branch checked out; its hash."""
    for rel, text in files.items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text(text, encoding="utf-8", newline="\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", message)
    return head(root)


def head(root, rev="HEAD"):
    return git(root, "rev-parse", rev).strip()


def on(root, branch, files, message):
    """A commit on another branch, and back to the item's."""
    git(root, "switch", "-q", branch)
    sha = put(root, files, message)
    git(root, "switch", "-q", "work")
    return sha


def closed(sha, mark="11111111", repo="repo"):
    """A state with one tick and its closing, as the tool writes it."""
    return STATE.format(closing=CLOSING.format(mark=mark, sha=sha)).replace("repo@", f"{repo}@")


def close(root, sha=None, mark="11111111", item="N7", state="state", repo="repo"):
    """The closing as the tool writes it, naming the branch's last commit unless another is given, with its page."""
    sha = sha or head(root)
    return put(root, {f"{state}/{item}.toml": closed(sha, mark, repo), "pages/P.md": f"{item} closed at {sha}\n"},
               "chore: close it")


def reopen(root):
    return put(root, {"state/N7.toml": STATE.format(closing=""), "pages/P.md": "open\n"}, "chore: reopen it")


def merge(root, *args, resolved=None, other="main"):
    """A merge into the item's branch as git makes it; with `resolved`, one git leaves unmerged, each file then
    written by hand."""
    done = subprocess.run(["git", "-C", str(root), "merge", "-q", "--no-ff", "-m", f"Merge branch '{other}' into work",
                           *args, other], env=ENV, capture_output=True)
    assert (done.returncode != 0) == (resolved is not None), "the merge did not go as the case expects"
    if resolved is not None:
        put(root, resolved, f"Merge branch '{other}' into work")
    return head(root)


def landed(root):
    """The item's pull request merged, and a new branch `work` cut from `main` after it; the merge's hash."""
    git(root, "switch", "-q", "main")
    git(root, "merge", "-q", "--no-ff", "-m", PULL, "work")
    git(root, "switch", "-q", "-C", "work", "main")
    return head(root)


def late(root):
    """A closing, and a commit of work after it; the work's hash."""
    close(root)
    return put(root, {"src/a.py": "a = 4\n"}, "fix: one more thing")


def begun(root, at=""):
    """A repository with a `main` and an item's branch `work`, checked out; `at` is the project's folder in it."""
    root.mkdir(parents=True)
    git(root, "init", "-q", "-b", "main")
    put(root, {f"{at}roadmap/a.toml": ROADMAP, f"{at}pages/P.md": "open\n", "src/a.py": "a = 1\n", "src/b.py": "b = 1\n"},
        "docs: start")
    git(root, "switch", "-q", "-c", "work")
    put(root, {"src/a.py": "a = 2\n", f"{at}state/N7.toml": STATE.format(closing="")}, "feat: work")
    return root


@pytest.fixture
def repo(tmp_path):
    return begun(tmp_path / "repo")


def after(root, span="main..work"):
    """How many closings of the range were judged, how many were not, and each finding as its sentence."""
    told = ops.closings(root, span)
    return len(told.judged), len(told.elsewhere), [say(one) for one in told.found]


def said(root, span="main..work"):
    """What the command finds of the branch against `main`, a sentence each."""
    return after(root, span)[2]


def codes(root, span="main..work"):
    return [one.code for one in ops.closings(root, span).found]


def refusal(root, span="main..work"):
    """The sentence of the command's refusal, with each finding that is why."""
    with pytest.raises(ops.Refused) as caught:
        ops.closings(root, span)
    return " ".join([str(caught.value), *(say(one) for one in caught.value.found)])


def blob(root, text):
    """A blob git holds, of the text given, for an entry planted in the index: a link, with no link on the disk."""
    done = subprocess.run(["git", "-C", str(root), "hash-object", "-w", "--stdin"], input=text.encode(), env=ENV,
                          capture_output=True, check=True)
    return done.stdout.decode().strip()


def plant(root, name, text):
    """An entry in the index under a name given as bytes, with no file on the disk: not every system's folders take
    every name."""
    entry = f"100644 {blob(root, text)}\t".encode() + name + b"\0"
    subprocess.run(["git", "-C", str(root), "update-index", "-z", "--index-info"], input=entry, env=ENV, check=True,
                   capture_output=True)


def answering(monkeypatch, verb, answer):
    """Git, answering as given whenever it is asked the word given; its other answers are its own."""
    real = repos.git

    def git_(where, *args, **how):
        if any(arg.startswith(verb) for arg in args[:4]):
            return answer if isinstance(answer, subprocess.CompletedProcess) or answer is None else \
                subprocess.CompletedProcess(args, 0, answer.encode(), b"")
        return real(where, *args, **how)
    monkeypatch.setattr(repos, "git", git_)


def files(root):
    """Every file under a folder, git's own too, with its bytes: what a command that writes nothing leaves as it was."""
    return {path.relative_to(root).as_posix(): path.read_bytes() for path in sorted(root.rglob("*")) if path.is_file()}
