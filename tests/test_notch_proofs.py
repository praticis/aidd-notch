"""The launcher `notch` before it names the last commit: each proof compared where its links lead, in `HEAD` and on the
disk, so that the commit holds what the closing judges. And what it asks of git runs no program that a repository's
settings name, but a filter, without which a tree that has one looks changed."""
import os
import subprocess
import sys

import pytest
from conftest import LAUNCHED, git, notch, put, state, swap
from test_notch import merged
from test_notch_fixes import fix_after_closing
from test_notch_routes import HIDDEN, grown_by, ticked
from two import carded

GUARD, REAL, OTHER = "src/books/guard.py", "src/books/real.py", "src/books/other.py"
TERM = "def guard():\n    pass\n"


def by_a_link(root, target="real.py"):
    """The proof is a link to one of two files, and both hold its term."""
    put(root, REAL, TERM)
    put(root, OTHER, f"# Another one.\n{TERM}")
    (root / GUARD).symlink_to(target)


def by_a_folder_that_is_a_link(root):
    put(root, REAL, TERM)
    (root / "lnk").symlink_to("src/books")


def named_as_an_option(root):
    put(root, "-x.md", TERM)


def by_a_link_to_a_name_with_other_line_ends(root):
    """Git stores a file by the attributes of its own name, not of the link's."""
    put(root, ".gitattributes", "*.bat text eol=crlf\n")
    put(root, "src/books/run.bat", TERM.replace("\n", "\r\n"))
    (root / GUARD).symlink_to("run.bat")


def cleaned_by_a_filter(root):
    """What git stores has no blank at the end of a line: the disk's text is not the commit's, and is not changed."""
    git(root, "config", "filter.own.clean", "sed 's/ *$//'")
    put(root, ".gitattributes", "guard.py filter=own\n")
    put(root, GUARD, TERM.replace("\n", "  \n"))


def done(root, proof, made):
    """An item's branch whose card grew by a step with this proof, ticked and committed: the commit's hash."""
    grown_by(root, proof)
    made(root)
    ticked(root, "B2:5")
    return git(root, "rev-parse", "HEAD").strip()


@pytest.mark.parametrize("proof, made", [
    (GUARD, by_a_link), ("lnk/real.py", by_a_folder_that_is_a_link), ("-x.md", named_as_an_option),
    (GUARD, by_a_link_to_a_name_with_other_line_ends), (GUARD, cleaned_by_a_filter)], ids=lambda one: getattr(one, "__name__", ""))
def test_close_takes_a_proof_that_the_commit_holds(repo, proof, made):
    commit = done(repo, proof, made)
    answer = notch(repo, "close", "B2")
    assert answer.returncode == 0, answer.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{commit}"]


def by_a_setting(root):
    git(root, "config", "core.autocrlf", "true")


def by_an_attribute(root):
    put(root, ".gitattributes", "* text=auto\n")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "attributes")


@pytest.mark.parametrize("converted", [by_a_setting, by_an_attribute], ids=lambda one: one.__name__)
def test_close_takes_a_proof_whose_bytes_the_commit_holds(repo, converted):
    """Committed before git converted its line ends: `git add` leaves such a file as it is."""
    done(repo, GUARD, lambda root: put(root, GUARD, TERM.replace("\n", "\r\n")))
    converted(repo)
    answer = notch(repo, "close", "B2")
    assert answer.returncode == 0, answer.stderr
    assert state(repo, "B2")["closed"]["commits"] == [f"shelf@{git(repo, 'rev-parse', 'HEAD').strip()}"]


def the_file_changed(root):
    git(root, "update-index", "--assume-unchanged", REAL)
    put(root, REAL, f"# Mended.\n{TERM}")


def the_file_changed_in_as_many_bytes(root):
    git(root, "update-index", "--assume-unchanged", REAL)
    put(root, REAL, TERM.replace("pass", "exit"))


def the_link_changed(root):
    git(root, "update-index", "--assume-unchanged", GUARD)
    (root / GUARD).unlink()
    (root / GUARD).symlink_to("other.py")


@pytest.mark.parametrize("hidden", [the_file_changed, the_file_changed_in_as_many_bytes, the_link_changed],
                         ids=lambda one: one.__name__)
def test_close_refuses_a_link_that_leads_to_another_text_on_the_disk(repo, hidden):
    """Behind `assume-unchanged`, which hides it from `status`: the closing would judge a text the commit lacks."""
    done(repo, GUARD, by_a_link)
    hidden(repo)
    answer = notch(repo, "close", "B2")
    assert answer.returncode == 2 and f"HEAD does not hold {GUARD} {HIDDEN}" in answer.stderr, answer.stderr
    assert "closed" not in state(repo, "B2")


def test_close_refuses_a_card_with_no_proof_in_the_commit(repo):
    """That it holds none is git's answer, not the want of one."""
    carded(repo, ["shelf"], (["docs/new.md"], []), name="B2")
    put(repo, ".git/info/exclude", "new.md\n")
    put(repo, "docs/new.md", "New.\n")
    put(repo, "state/B2.toml", '[done]\n1 = { on = "2026-11-24", by = "agent", mark = "00000000" }\n')
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "another card")
    answer = notch(repo, "close", "B2")
    assert answer.returncode == 2 and f"HEAD does not hold docs/new.md {HIDDEN}" in answer.stderr, answer.stderr


def test_close_refuses_a_link_by_a_path_of_this_disk(repo):
    """It leads nowhere in a commit, which another clone has elsewhere: what is said of it speaks of links."""
    done(repo, GUARD, lambda root: by_a_link(root, root / REAL))
    answer = notch(repo, "close", "B2")
    assert answer.returncode == 2 and answer.stderr.endswith("or where its links lead\n"), answer.stderr


@pytest.mark.parametrize("slip", ['"src/books/gu\\u0000ard.py"', "3"], ids=["a path no system takes", "a number"])
def test_close_leaves_a_proof_out_of_form_to_the_tool(repo, slip):
    """It stops no git that the launcher runs, nor the launcher."""
    done(repo, GUARD, by_a_link)
    swap(repo, "cards/B2.toml", f'"{GUARD}"', slip)
    git(repo, "commit", "-q", "-a", "-m", "a slip")
    answer = notch(repo, "close", "B2")
    assert answer.returncode == 2 and "run `check`" in answer.stderr and "Traceback" not in answer.stderr, answer.stderr


def test_close_says_when_git_does_not_list_the_commit(repo, tmp_path):
    """Not that the proofs are missing from it: git may be past its time, or lack an object in a partial clone."""
    done(repo, GUARD, by_a_link)
    fake = tmp_path / "bin" / "git"
    put(tmp_path, "bin/git", '#!/bin/sh\nPATH="${PATH#*:}"\ncase " $* " in *" ls-tree "*) exit 1;; esac\nexec git "$@"\n')
    fake.chmod(0o755)
    answer = subprocess.run([sys.executable, str(repo / "notch"), "close", "B2"], capture_output=True, text=True,
                            env={**LAUNCHED, "PATH": f"{fake.parent}{os.pathsep}{os.environ['PATH']}"})
    assert answer.returncode == 2 and "closed" not in state(repo, "B2")
    assert answer.stderr == "notch: git does not say what HEAD holds of the card's proofs: try again\n"


def on_the_branch(root):
    done(root, GUARD, by_a_link)


def on_main(root):
    merged(root, "B2:3", "B2:4")


@pytest.mark.parametrize("where", [on_the_branch, on_main, fix_after_closing], ids=lambda one: one.__name__)
def test_close_runs_no_monitor_no_hook_of_the_index_and_no_diff_of_a_user(repo, tmp_path, where):
    """`git status` runs the first two, the hook when it writes what it learned of a file whose times changed; `git diff`
    runs the third, on the route of a fix."""
    where(repo)
    ran, spy = tmp_path / "ran", tmp_path / "spy"
    put(tmp_path, "spy", f'#!/bin/sh\necho "$0" >> {ran}\n')
    put(repo, ".git/hooks/post-index-change", spy.read_text(encoding="utf-8"))
    for program in (spy, repo / ".git" / "hooks" / "post-index-change"):
        program.chmod(0o755)
    git(repo, "config", "core.fsmonitor", str(spy))
    git(repo, "config", "diff.external", str(spy))
    os.utime(repo / "src" / "books" / "model.py", (1, 1))
    git(repo, "status", "--porcelain")
    assert {os.path.basename(line) for line in ran.read_text(encoding="utf-8").splitlines()} == {"spy", "post-index-change"}
    ran.unlink()
    os.utime(repo / "src" / "books" / "model.py", (2, 2))
    answer = notch(repo, "close", "B2")
    assert answer.returncode == 0 and not ran.exists(), (answer.stderr, ran.exists() and ran.read_text(encoding="utf-8"))
