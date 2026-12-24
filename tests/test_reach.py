"""A proof in a repository that is not the root's: read only inside its folder, as a proof of the root is inside the
root, and said, when that folder is not there, as one that no one looked at."""
import os
import subprocess
import sys

import pytest
from conftest import ASCII, ask, put, said_in, written
from two import BESIDE, carded, committed, declare, ticked

from aidd_notch import ops
from aidd_notch.findings import say
from aidd_notch.inside import GITS, UNWRITTEN
from aidd_notch.reach import OUT

AWAY = "is not checked: the repository lib is not at ../lib"


@pytest.fixture
def beside(project):
    """The example with a repository beside it, of which `check` asks no more than a `.git` in its folder."""
    declare(project, BESIDE)
    put(project.parent, "lib/.git/HEAD", "ref: refs/heads/main\n")
    put(project.parent, "lib/src/api.py", "def listed():\n")
    return project


def done(root, capsys, *steps):
    ticked(root, capsys, ["shelf", "lib"], *steps)


def said(root):
    """What `check` says of B3, each finding with no place."""
    return [say(f).partition(": step ")[2].partition(": ")[2] for f in ops.check(root)[1] if f.file == "cards/B3.toml"]


def test_a_proof_is_read_in_its_repository(beside, capsys):
    """The file and the terms are looked for in the folder of the proof's repository, and the terms of a step in the
    proofs of both."""
    put(beside, "docs/books.md", "The shelf.\n")
    done(beside, capsys, (["lib:src/api.py"], ["def listed"]),
           (["docs/books.md", "lib:./src//api.py"], ["The shelf", "def listed"]))
    assert ops.check(beside)[1] == [] and "`lib:src/api.py`" in (beside / "pages/cards/B3.md").read_text(encoding="utf-8")
    put(beside.parent, "lib/src/api.py", "def shown():\n")
    put(beside, "src/api.py", "def listed():\n")
    assert said(beside) == ["no proof holds `def listed`"] * 2
    (beside.parent / "lib" / "src" / "api.py").unlink()
    assert said(beside) == ["the proof lib:src/api.py does not exist", "no proof holds `def listed`",
                            "the proof lib:./src//api.py does not exist", "no proof holds `def listed`"]


@pytest.mark.parametrize("target, why", [
    ("../shelf/docs/books.md", OUT), ("{top}/shelf/docs/books.md", OUT), ("../../secret", OUT), ("{top}/secret", OUT),
    ("no/../../secret", OUT), (".git/HEAD", GITS), ("../lib/.git/HEAD", GITS), ("src/../.GIT/HEAD", GITS)])
def test_a_link_out_of_its_repository_is_not_read(beside, capsys, target, why):
    """A link to the project's root is one to the outside, though the project reads both: what it leads to is in no
    answer, and nothing of it either."""
    put(beside, "docs/books.md", "The shelf.\n")
    put(beside.parent, "secret", "The shelf.\n")
    done(beside, capsys, (["lib:src/api.py"], []))
    (beside.parent / "lib" / "src" / "api.py").unlink()
    (beside.parent / "lib" / "src" / "api.py").symlink_to(target.format(top=beside.parent)
                                                          if target.startswith("{") else f"../{target}")
    assert said(beside) == [f"the proof lib:src/api.py cannot be read: {why}"]
    code, out = ask(beside, capsys, "step", "B3", "1", "--by", "agent", "--again")
    assert code == 2 and why in out and "secret" not in out, out


@pytest.mark.parametrize("target", ["other.py", "../src/other.py", "../../lib/src/other.py", "{top}/lib/src/other.py"])
def test_a_link_inside_its_repository_is_followed(beside, capsys, target):
    """As in the root: also one that goes out of the folder and comes back, which a closing then refuses."""
    put(beside.parent, "lib/src/other.py", "def listed():\n")
    (beside.parent / "lib" / "src" / "api.py").unlink()
    (beside.parent / "lib" / "src" / "api.py").symlink_to(target.format(top=beside.parent))
    done(beside, capsys, (["lib:src/api.py"], ["def listed"]))
    assert ops.check(beside)[1] == []


@pytest.mark.parametrize("place", ["..", "../..", "../real", "../linked", "inner", "../deep/one"])
def test_a_repository_may_be_around_the_root_or_in_it_or_a_link(project, capsys, place):
    declare(project, {"shelf": ".", "lib": place})
    where = project.parent / "real" if place == "../linked" else project / place
    put(where, ".git", "gitdir: elsewhere\n")
    put(where, "src/other.py", "def listed():\n")
    if place == "../linked":
        (project.parent / "linked").symlink_to("real")
    (where / "src" / "api.py").symlink_to(os.path.realpath(where / "src" / "other.py"))
    (where / "src" / "up.py").symlink_to("../../" * 12 + "etc/passwd")
    done(project, capsys, (["lib:src/api.py"], ["def listed"]))
    assert ops.check(project)[1] == []
    carded(project, ["shelf", "lib"], (["lib:src/up.py"], []))
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent")
    assert code == 2 and f"the proof lib:src/up.py cannot be read: {OUT}" in out, out


def away(root):
    """The repository is not there: no folder."""
    (root.parent / "lib").rename(root.parent / "elsewhere")


def common(root):
    """A folder with the file and no `.git`: a download, or a submodule not fetched."""
    (root.parent / "lib" / ".git" / "HEAD").unlink()
    (root.parent / "lib" / ".git").rmdir()


@pytest.mark.parametrize("gone", [away, common])
def test_a_repository_out_of_reach_is_said(beside, capsys, gone):
    """A ticked step with a proof there is a finding of its own, with no other of that step: no one looked for the terms.
    No step of that item is ticked, as with a proof missing, and those of another item are."""
    put(beside, "docs/books.md", "The shelf.\n")
    done(beside, capsys, (["docs/books.md"], []), (["docs/books.md", "lib:src/api.py"], ["def listed"]))
    gone(beside)
    assert said(beside) == [f"the proof lib:src/api.py {AWAY}"] and ask(beside, capsys, "check")[0] == 1
    kept = written(beside)
    for args in (("step", "B3", "1", "--by", "agent", "--again"), ("step", "B3", "2", "--by", "agent", "--again")):
        code, out = ask(beside, capsys, *args)
        assert code == 2 and AWAY in out and written(beside) == kept, out
    code, out = ask(beside, capsys, "step", "B2", "1", "--by", "agent", "--again")
    assert code == 0, out


@pytest.mark.skipif(sys.platform in ("darwin", "win32"), reason="a folder's name there is in no locale's encoding")
def test_a_repository_whose_name_the_locale_cannot_write_is_a_finding(project, capsys):
    """As a proof of the root's of such a name: no command fails for it, and nothing is written."""
    commit = committed(project.parent / "préstamos", {"src/api.py": "def listed():\n"})
    declare(project, {"shelf": ".", "lib": "../préstamos"})
    why = f"the proof lib:src/api.py cannot be read: {UNWRITTEN}"
    shut = ("close", "B3", "--by", "author", "--commit", f"lib@{commit}", "--commit", f"shelf@{commit}")
    for proof, code, says, args in (
            ("lib:src/api.py", 1, why, ("check",)),
            ("lib:src/api.py", 2, why, ("step", "B3", "1", "--by", "agent", "--again")),
            ("docs/a.md", 2, f"- lib@{commit}: its repository cannot be reached", shut)):
        put(project, "docs/a.md", "def listed():\n")
        ticked(project, capsys, ["shelf", "lib"], ([proof], ["def listed"]))
        kept = written(project)
        done, out, err = said_in(project, ASCII, *args)
        assert done == code and says in (out + err).decode() and written(project) == kept, (args, out, err)


def test_a_repository_no_longer_declared_is_a_finding(beside, capsys):
    """Of the card, and of the step that has a proof there: no one looks for it in the root's folder instead."""
    done(beside, capsys, (["lib:src/api.py"], ["def listed"]))
    declare(beside, {"shelf": "."})
    assert [f.code for f in ops.check(beside)[1]] == ["repo-undeclared"] * 2


def test_a_step_not_ticked_asks_for_no_repository(beside, capsys):
    """With no tick on it, the step is only what is to be done: `check` is clean without its repository, and the other
    steps are ticked; its own tick is refused."""
    put(beside, "docs/books.md", "The shelf.\n")
    carded(beside, ["shelf", "lib"], (["docs/books.md"], []), (["lib:src/api.py"], ["def listed"]))
    away(beside)
    assert ask(beside, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    assert ops.check(beside)[1] == [] and ask(beside, capsys, "check")[0] == 0
    kept = written(beside)
    code, out = ask(beside, capsys, "step", "B3", "2", "--by", "agent")
    assert code == 2 and f"the proof lib:src/api.py {AWAY}" in out and written(beside) == kept, out


def test_check_runs_no_program_for_another_repository(beside, capsys, monkeypatch):
    done(beside, capsys, (["lib:src/api.py"], ["def listed"]))

    def none(*args, **kwargs):
        raise AssertionError("a program was run")
    monkeypatch.setattr(subprocess, "Popen", none)
    for command in (("check",), ("status",), ("marks",), ("render",)):
        assert ask(beside, capsys, *command)[0] == 0


@pytest.mark.parametrize("end, start", [("def lis", "ted():\n"), ("def", "listed():\n")], ids=["in a word", "at a space"])
def test_a_term_cut_between_two_proofs_is_missing(project, capsys, end, start):
    """The end of a file and the start of the next make no term."""
    put(project, "docs/a.md", end)
    put(project, "docs/b.md", start)
    carded(project, ["shelf"], (["docs/a.md", "docs/b.md"], ["def listed"]))
    kept = written(project)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent")
    assert code == 2 and "no proof holds `def listed`" in out and written(project) == kept, out
