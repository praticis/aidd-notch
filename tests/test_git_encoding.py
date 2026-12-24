"""What git says, on a system whose encoding is not UTF-8: the TOML it keeps is UTF-8 all the same, and its complaints
are in the system's own encoding."""
import os
import shutil
import subprocess
import sys

import pytest
from conftest import ASCII, LAUNCHED, git, notch, put, said_in, state, swap
from two import close, committed, ticked

# A `git` that complains at each answer, a sound one too, as one in French does on a Latin-1 system.
GIT = """#!/bin/sh
"{git}" "$@" 2>/dev/null; code=$?; printf 'fatal\\240: d\\351p\\364t\\n' >&2; exit $code
"""
# A Python on Windows, up to 3.14: a file's name is UTF-8, and a text whose encoding no one says is cp1252.
WINDOWS = "import locale\nlocale.getencoding = lambda: 'cp1252'\n"
# A Python that fails where a text is read and no one says its encoding.
STRICT = {"PYTHONWARNDEFAULTENCODING": "1", "PYTHONWARNINGS": "error::EncodingWarning"}


@pytest.fixture
def latin(tmp_path):
    """The environment of that `git`, under a Python that takes every text for UTF-8, as 3.15 does by itself."""
    fake = tmp_path / "bin" / "git"
    fake.parent.mkdir()
    fake.write_text(GIT.format(git=shutil.which("git")), encoding="utf-8")
    fake.chmod(0o755)
    return {"PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}", "PYTHONUTF8": "1"}


def asked(command, env):
    mine = {key: value for key, value in LAUNCHED.items() if key not in ("PYTHONIOENCODING", "LC_CTYPE")}
    return subprocess.run([sys.executable, *command], env={**mine, **env}, capture_output=True, encoding="utf-8")


def begun(root, hidden=""):
    """A branch, its name and the card with accents, that does all of an item `origin/main` has no state of; with a
    proof that git is told to ignore once it is ticked, when one is given."""
    ticks = (root / "state" / "B2.toml").read_text(encoding="utf-8")
    git(root, "rm", "-q", "state/B2.toml")
    swap(root, "cards/B2.toml", "Do not store the book's cover", "Do not store the book's cover, the índice")
    if hidden:
        swap(root, "cards/B2.toml", '"src/books/test_api.py"', f'"src/books/test_api.py", "{hidden}"')
    git(root, "commit", "-q", "-a", "-m", "an item not begun")
    git(root, "update-ref", "refs/remotes/origin/main", "main")
    git(root, "switch", "-q", "-c", "correção")
    put(root, "state/B2.toml", ticks)
    if hidden:
        put(root, hidden, "what the work left\n")
    for n in ("3", "4"):
        assert notch(root, "step", "B2", n).returncode == 0
    if hidden:
        put(root, ".git/info/exclude", f"{hidden}\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "the item's work")


def test_what_git_keeps_is_read_as_utf_8_on_an_ascii_system(repo):
    begun(repo)
    done = asked([repo / "notch", "close", "B2"], ASCII)
    assert done.returncode == 0, done.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{git(repo, 'rev-parse', 'HEAD').strip()}"]


def test_a_commit_is_asked_for_a_name_the_system_cannot_write(project, capsys):
    put(project, "docs/índice.md", "The shelf.\n")
    ticked(project, capsys, ["shelf"], (["docs/índice.md"], []))
    lib, commit = committed(project, {"README": "None yet."}), committed(project)
    assert close(project, capsys, f"shelf@{commit}")[0] == 0
    code, _, err = said_in(project, ASCII, "close", "B3", "--again", "--commit", f"shelf@{lib}")
    assert code == 2 and f"shelf@{lib}: does not hold docs/\\xedndice.md, the proof of step 1" in err.decode(), err
    assert said_in(project, ASCII, "close", "B3", "--again", "--commit", f"shelf@{commit}")[0] == 0


@pytest.mark.skipif(sys.getfilesystemencoding() != "utf-8", reason="a file's name is UTF-8 on Windows")
def test_a_proof_git_hides_is_seen_whatever_its_name(repo, tmp_path):
    """Its name read in cp1252 is another one, not on the disk: the commit named would lack the proof, unsaid."""
    begun(repo, "índice.md")
    (tmp_path / "sitecustomize.py").write_text(WINDOWS, encoding="utf-8")
    windows = {"PYTHONPATH": str(tmp_path), "PYTHONUTF8": "0", "LC_ALL": "C.UTF-8"}
    done = asked([repo / "notch", "close", "B2"], windows)
    assert done.returncode == 2 and "HEAD does not hold" in done.stderr, done.stderr
    assert "closed" not in state(repo, "B2")


@pytest.mark.skipif(sys.platform in ("darwin", "win32"), reason="a file's name there is in no locale's encoding")
def test_a_branch_whose_name_is_not_utf_8_closes(repo):
    begun(repo)
    git(repo, "branch", "-m", os.fsdecode("correção".encode("latin-1")))
    done = notch(repo, "close", "B2")
    assert done.returncode == 0, done.stderr


def test_no_answer_of_git_is_read_in_the_encoding_the_system_has(repo):
    begun(repo)
    done = asked([repo / "notch", "close", "B2"], STRICT)
    assert done.returncode == 0, done.stderr


def test_a_complaint_that_answers_the_launcher_is_not_read(repo, latin):
    begun(repo)
    done = asked([repo / "notch", "close", "B2"], latin)
    assert done.returncode == 0, done.stderr


def test_a_complaint_that_stops_git_is_said_with_its_bytes_escaped(repo, latin):
    begun(repo)
    shutil.rmtree(repo / ".git")
    done = asked([repo / "notch", "close", "B2"], latin)
    assert (done.returncode, done.stderr) == (2, "notch: fatal\\xa0: d\\xe9p\\xf4t\n")
    package = ["-m", "aidd_notch", "--root", repo, "close", "B2", "--by=author", "--commit=shelf@3f9c2ab"]
    done = asked(package, {**latin, **STRICT})
    assert done.returncode == 2 and "git cannot be asked from" in done.stderr, done.stderr
