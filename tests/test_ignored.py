"""A proof that git ignores, which no commit would hold: its step is not ticked, whoever says that git ignores it. And
what the tool asks of git runs no program that a repository's settings name."""
import subprocess

import pytest
from conftest import ask, git, put, state, swap, written
from two import API, BESIDE, carded, close, committed, declare, ticked

from aidd_notch import ops, repos

BOOKS = "docs/books.md"


def step(root, capsys, n=1):
    return ask(root, capsys, "step", "B3", str(n), "--by", "agent")


def by_the_root(root, monkeypatch):
    put(root, ".gitignore", "docs/\n")


def by_a_folder(root, monkeypatch):
    put(root, "docs/.gitignore", "*.md\n")


def by_the_clone(root, monkeypatch):
    put(root, ".git/info/exclude", "books.md\n")


def by_the_user(root, monkeypatch):
    put(root.parent, "home/ignore", "books.md\n")
    put(root.parent, "home/config", f"[core]\n\texcludesFile = {root.parent / 'home' / 'ignore'}\n")
    monkeypatch.setenv("GIT_CONFIG_GLOBAL", str(root.parent / "home" / "config"))


def by_a_git_around(root, monkeypatch):
    """The root has no git of its own, and the one that answers for it keeps nothing of it."""
    subprocess.run(["rm", "-rf", str(root / ".git")], check=True)
    committed(root.parent, {".gitignore": "shelf/\n"})


@pytest.mark.parametrize("ignoring", [by_the_root, by_a_folder, by_the_clone, by_the_user, by_a_git_around],
                         ids=lambda one: one.__name__)
@pytest.mark.parametrize("proof", [BOOKS, "./docs//books.md", "docs/books.md/."])
def test_a_proof_git_ignores_is_not_ticked(project, capsys, monkeypatch, ignoring, proof):
    """The refusal says the way out, and nothing is written; once git holds the file, or ignores it no more, the step is
    ticked."""
    git(project, "init", "-q")
    carded(project, ["shelf"], ([proof], []))
    put(project, BOOKS, "The shelf.\n")
    ignoring(project, monkeypatch)
    kept = written(project)
    code, out = step(project, capsys)
    assert code == 2 and written(project) == kept and out == (
        f"step 1 of B3 is not ticked:\n- git ignores {proof}: add it to its repository, or give the step another proof\n")
    held = project.parent if ignoring is by_a_git_around else project
    git(held, "add", "-f", str(project / BOOKS))
    assert step(project, capsys)[0] == 0


def test_a_proof_the_git_of_its_repository_ignores_is_not_ticked(project, capsys):
    """Each proof is asked of its own git: the root's pattern says nothing of the other's file, and the other way."""
    declare(project, BESIDE)
    committed(project)
    committed(project.parent / "lib", {"src/api.py": API})
    put(project, ".gitignore", "*.py\n")
    put(project.parent, "lib/.gitignore", "*.md\n")
    for rel in (BOOKS, "src/api.py"):
        put(project, rel, API)
        put(project.parent / "lib", rel.replace("api", "new"), API)
    ticked(project, capsys, ["shelf", "lib"], ([BOOKS], []), (["lib:src/new.py"], []))
    carded(project, ["shelf", "lib"], ([BOOKS, "src/api.py", "lib:src/new.py", f"lib:{BOOKS}"], []))
    code, out = step(project, capsys)
    assert code == 2 and [line.partition(":")[0] for line in out.splitlines()[1:]] == ["- git ignores src/api.py", "- git ignores lib"]


def tracked(root, monkeypatch):
    put(root, BOOKS, "The shelf.\n")
    committed(root)
    put(root, ".gitignore", "docs/\n")


def tracked_in_a_hook(root, monkeypatch):
    """A hook of `commit -a` gives every git it calls the index of the commit under way."""
    tracked(root, monkeypatch)
    monkeypatch.setenv("GIT_INDEX_FILE", str(root / ".git" / "another"))


def not_committed(root, monkeypatch):
    put(root, ".gitignore", "*.py\n")


def with_no_git(root, monkeypatch):
    subprocess.run(["rm", "-rf", str(root / ".git")], check=True)
    put(root, ".gitignore", "docs/\n")


def with_git_not_installed(root, monkeypatch):
    put(root, ".gitignore", "docs/\n")
    monkeypatch.setenv("PATH", str(root / "docs"))


def by_a_folder_that_is_a_link(root, monkeypatch):
    """Git does not answer for a path beyond a link: the closing does, by the commit."""
    (root / "texts").mkdir()
    (root / "docs").rename(root / "kept")
    (root / "docs").symlink_to("texts")
    put(root, ".gitignore", "*.md\n")


@pytest.mark.parametrize("left", [tracked, tracked_in_a_hook, not_committed, with_no_git, with_git_not_installed,
                                  by_a_folder_that_is_a_link], ids=lambda one: one.__name__)
def test_a_proof_git_does_not_say_it_ignores_is_ticked(project, capsys, monkeypatch, left):
    git(project, "init", "-q")
    carded(project, ["shelf"], ([BOOKS], []))
    left(project, monkeypatch)
    put(project, BOOKS, "The shelf.\n")
    code, out = step(project, capsys)
    assert code == 0 and "1" in state(project, "B3")["done"], out


def test_a_git_around_a_declared_repository_does_not_answer_for_it(project, capsys):
    """Its folder has an empty `.git`, and the git around it ignores all of it: a closing says that no git answers."""
    declare(project, BESIDE)
    committed(project)
    committed(project.parent, {".gitignore": "lib/\n"})
    put(project.parent, "lib/src/api.py", API)
    (project.parent / "lib" / ".git").mkdir()
    ticked(project, capsys, ["shelf", "lib"], (["lib:src/api.py"], ["def listed"]))


def test_a_proof_ignored_after_its_tick_stays_as_it_is(project, capsys):
    """`check` runs no git, and the other steps of the card are ticked: the closing asks the commit."""
    put(project, BOOKS, "The shelf.\n")
    put(project, "docs/late.txt", "Late.\n")
    git(project, "init", "-q")
    carded(project, ["shelf"], ([BOOKS], []), (["docs/late.txt"], []))
    assert step(project, capsys)[0] == 0
    put(project, ".gitignore", "*.md\n")
    assert ops.check(project)[1] == [] and step(project, capsys, 2)[0] == 0
    code, out = close(project, capsys, f"shelf@{committed(project)}")
    assert code == 2 and f"does not hold {BOOKS}, the proof of step 1" in out, out


def test_an_edited_step_whose_proof_git_ignores_is_not_ticked_again(project, capsys):
    put(project, BOOKS, "The shelf.\n")
    git(project, "init", "-q")
    ticked(project, capsys, ["shelf"], ([BOOKS], []))
    swap(project, "cards/B3.toml", 'do = "Step 1."', 'do = "Step 1, in other words."')
    put(project, ".gitignore", "docs/\n")
    kept = written(project)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent", "--again")
    assert code == 2 and f"git ignores {BOOKS}" in out and written(project) == kept, out


# Each key of git's configuration that names a program, for what git does with a file, a commit or a diff.
PROGRAMS = ["core.fsmonitor", "core.pager", "core.editor", "core.sshCommand", "core.askPass", "core.alternateRefsCommand",
            "filter.own.clean", "filter.own.smudge", "filter.own.process", "diff.own.textconv", "diff.own.command",
            "diff.external", "merge.own.driver", "gpg.program", "gpg.ssh.program", "credential.helper",
            "alias.cat-file", "alias.rev-parse", "alias.ls-tree", "alias.check-ignore"]


def test_asking_git_runs_no_program(project, capsys):
    """A tick, a closing and a closing again, over two repositories whose settings name a program at each place git takes
    one, and whose attributes ask for it at each file."""
    declare(project, BESIDE)
    put(project, BOOKS, "The shelf.\n")
    lib = project.parent / "lib"
    ran, spy = project.parent / "ran", project.parent / "spy"
    spy.write_text(f'#!/bin/sh\necho "$0 $*" >> {ran}\ncat\n', encoding="utf-8")
    spy.chmod(0o755)
    attributes = {".gitattributes": "* filter=own diff=own merge=own\n"}
    commits = [f"lib@{committed(lib, {'src/api.py': API, **attributes})}"]
    for name, text in attributes.items():
        put(project, name, text)
    committed(project)
    ticked(project, capsys, ["shelf", "lib"], ([BOOKS, "lib:src/api.py"], ["def listed"]))
    commits.append(f"shelf@{committed(project)}")
    for where in (project, lib):
        for key in PROGRAMS:
            git(where, "config", key, f"!{spy}" if key.startswith("alias.") else str(spy))
        for hook in ("post-index-change", "reference-transaction", "pre-commit"):
            put(where, f".git/hooks/{hook}", spy.read_text(encoding="utf-8"))
            (where / ".git" / "hooks" / hook).chmod(0o755)
    git(lib, "status", "--short")
    assert ran.exists()
    ran.unlink()
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent", "--again")[0] == 0
    assert close(project, capsys, *commits)[0] == 0 and close(project, capsys, again=True)[0] == 0
    assert not ran.exists(), ran.read_text(encoding="utf-8")


def test_check_asks_git_nothing(project, monkeypatch):
    monkeypatch.setattr(repos, "git", lambda *args, **kwargs: pytest.fail("git was run"))
    assert ops.check(project)[1] == []
