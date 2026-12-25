"""What follows a closing, and the closing itself, where a repository is less plain: a project below the top of its git
with files beside its folders, a merge of three, a mode or a link changed, a states' folder that moves, hashes of another
kind, a clone that lacks a side, a clock that was behind. Each is judged as the plain case is."""
import os
import subprocess
import sys
import tempfile

import pytest
from closings_repo import (AFTER, AT, MOVES, STATE, after, answering, begun, blob, close, closed, files,  # noqa: F401
                        head, landed, merge, on, put, refusal, reopen, repo, said)
from conftest import ENV, git
from pr_repo import ROADMAP
from two import declare

from aidd_notch import ops, repos

OVER = AT + "was written over another closing that the range wrote"


@pytest.mark.parametrize("beside", ["proj/README.md", "proj/notch.toml", "proj/kept/README.md"])
def test_a_file_beside_the_folders_of_a_root_below_its_top_hides_no_closing(tmp_path, beside):
    top = begun(tmp_path / "repo", at="proj/")
    kept = "proj/kept/st" if "kept" in beside else "proj/state"
    text = '[paths]\nstate = "kept/st"\n' if "kept" in beside else ""
    put(top, {beside: "", **({"proj/notch.toml": text} if text else {})}, "docs: a file")
    put(top, {f"{kept}/N7.toml": closed(head(top)), "proj/pages/P.md": "closed\n"}, "chore: close it")
    assert after(top / "proj") == (1, 0, [])
    sha = put(top, MOVES, "fix: one more thing")
    assert [line.partition("changes ")[2] for line in said(top / "proj")] == ["'src/a.py'"] and sha


@pytest.mark.parametrize("sides", [("main~1", "side"), ("side", "main~1")])
def test_a_merge_of_three_that_drops_a_side_is_found(repo, sides):
    """Its tree is the branch's own, which says nothing of what the others brought."""
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    git(repo, "switch", "-q", "-c", "side", "main~1")
    put(repo, {"src/c.py": "c = 1\n"}, "feat: a side branch")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge branch 'side'", "side")
    git(repo, "switch", "-q", "work")
    git(repo, "merge", "-q", "-s", "ours", "-m", "Merge two branches into work", *sides)
    lost = {"main~1": "src/b.py", "side": "src/c.py"}[sides[0]]
    assert said(repo) == [f"{AFTER}{head(repo)[:7]} changes 'src/a.py, {lost}'"]


@pytest.mark.parametrize("way", ["the base's first", "the base's between", "another item's too"])
def test_a_closing_the_range_wrote_on_a_commit_of_the_base_and_wrote_over_is_found(repo, way):
    old = landed(repo)
    if way == "another item's too":
        on(repo, "main", {"state/N8.toml": closed(old)}, "chore: close another item there")
        git(repo, "merge", "-q", "--ff-only", "main")
    if way == "the base's between":
        close(repo, sha=put(repo, {"src/a.py": "a = 4\n"}, "fix: a defect"))
    close(repo, sha=old)
    close(repo, sha=put(repo, {"src/a.py": "a = 5\n"}, "fix: one more thing"))
    assert after(repo) == (1, 0, [OVER])


@pytest.mark.parametrize("main", ["corrects it", "takes it out", "lost its commit, and corrects it"])
def test_a_closing_of_the_base_corrected_while_the_base_changes_it_too_is_not_the_ranges(repo, main):
    """What the branch wrote over was the base's, which has another now, or none; the branch had written another state."""
    close(repo)
    landed(repo)
    if "lost" in main:
        on(repo, "main", {"state/N7.toml": closed("0" * 40)}, "chore: a closing whose commit a squash lost")
        git(repo, "merge", "-q", "--ff-only", "main")
    moved = on(repo, "main", {"src/m.py": "a = 2\n"}, "refactor: move the proof")
    on(repo, "main", {"state/N7.toml": STATE.format(closing="") if "out" in main else closed(moved)}, "chore: the closing")
    put(repo, {"state/N8.toml": STATE.format(closing="")}, "feat: a step of another item")
    close(repo, sha=put(repo, {"src/w.py": "a = 2\n"}, "refactor: move the proof here"))
    assert after(repo) == (1, 0, [])


def test_a_closing_of_the_base_is_not_the_ranges_for_one_of_its_own_taken_out(repo):
    """The branch closed the item and took that out; then the base closed it, by itself, and git merged both alone."""
    theirs = head(repo)
    git(repo, "branch", "-f", "main")
    put(repo, {"src/c.py": "c = 1\n"}, "feat: more work")
    close(repo)
    put(repo, {"state/N7.toml": STATE.format(closing=""), "pages/P.md": "open\n"}, "chore: reopen it")
    on(repo, "main", {"state/N7.toml": closed(theirs)}, "chore: close it")
    merge(repo)
    assert after(repo) == (0, 0, [])


def test_a_closing_the_range_took_out_is_the_ranges_though_the_base_corrected_it(repo):
    """The fix after it is in neither the base's old closing nor its new one."""
    close(repo)
    landed(repo)
    reopen(repo)
    fix = put(repo, {"src/a.py": "a = 4\n"}, "fix: a defect of it")
    moved = on(repo, "main", {"src/moved.py": "a = 2\n"}, "refactor: move the proof")
    on(repo, "main", {"state/N7.toml": closed(moved)}, "chore: close it again")
    merge(repo, resolved={"state/N7.toml": closed(moved)})
    told, _, lines = after(repo)
    assert told == 1 and f"{AFTER}{fix[:7]} changes 'src/a.py'" in lines


def test_a_closing_taken_out_put_back_and_taken_out_again_is_the_ranges(repo):
    """What the first of the two took out was the base's, whatever the range wrote after it."""
    close(repo)
    landed(repo)
    theirs = (repo / "state/N7.toml").read_text(encoding="utf-8")
    reopen(repo)
    fix = put(repo, {"src/a.py": "a = 4\n"}, "fix: a defect of it")
    put(repo, {"state/N7.toml": theirs}, "chore: put it back")
    reopen(repo)
    moved = on(repo, "main", {"src/moved.py": "a = 2\n"}, "refactor: move the proof")
    on(repo, "main", {"state/N7.toml": closed(moved)}, "chore: close it again")
    merge(repo, resolved={"state/N7.toml": closed(moved)})
    told, _, lines = after(repo)
    assert told == 1 and f"{AFTER}{fix[:7]} changes 'src/a.py'" in lines


@pytest.mark.parametrize("first", ["its whole hash", "another repository's too", "another repository's alone",
                                   "another repository's in its place"])
def test_a_closing_of_the_base_corrected_in_two_steps_is_not_the_ranges(repo, first):
    declare(repo, {"repo": ".", "lib": "../lib"})
    named = put(repo, {}, "chore: two repositories")
    alone = first == "another repository's alone"
    theirs = closed("1111111", repo="lib") if alone else closed(named[:7])
    put(repo, {"state/N7.toml": theirs}, "chore: close it")
    landed(repo)
    mine = {"its whole hash": closed(named), "another repository's too": theirs.replace('"]\n', '", "lib@1111111"]\n')}.get(
        first, closed("2222222", repo="lib"))
    put(repo, {"state/N7.toml": mine}, "chore: the first step")
    close(repo, sha=put(repo, {"src/moved.py": "a = 2\n"}, "refactor: move the proof"))
    assert after(repo) == (1, 0, [])


def test_a_closing_of_the_base_put_back_and_then_corrected_is_not_the_ranges(repo):
    """Corrected with its card, and first on a commit before the card's: the base's own is put back, and corrected on the
    card's commit."""
    close(repo)
    old = landed(repo)
    theirs = (repo / "state/N7.toml").read_text(encoding="utf-8")
    card = put(repo, {"cards/N7.toml": "item = 'N7'\n"}, "docs: the right proof")
    close(repo, sha=old)
    assert after(repo) == (1, 0, [f"{AFTER}{card[:7]} changes 'cards/N7.toml'"])
    put(repo, {"state/N7.toml": theirs}, "chore: put the closing back")
    close(repo, sha=card)
    assert after(repo) == (1, 0, [])


def test_the_roots_own_git_declared_above_the_root_is_the_roots(tmp_path):
    top = begun(tmp_path / "repo", at="proj/")
    declare(top / "proj", {"repo": ".", "code": ".."})
    put(top, {}, "chore: declare the repositories")
    put(top, {"proj/state/N7.toml": closed(head(top), repo="code"), "proj/pages/P.md": "closed\n"}, "chore: close it")
    sha = put(top, MOVES, "fix: one more thing")
    assert after(top / "proj") == (1, 0, [f"{AFTER}{sha[:7]} changes 'src/a.py'"])


def test_a_file_that_becomes_a_link_or_a_program_is_a_change(repo):
    close(repo)
    git(repo, "update-index", "--chmod=+x", "src/b.py")
    git(repo, "commit", "-q", "-m", "chore: a program")
    mode = head(repo)
    git(repo, "update-index", "--cacheinfo", f"120000,{blob(repo, 'b.py')},src/a.py")
    git(repo, "commit", "-q", "-m", "chore: a link")
    assert said(repo) == [f"{AFTER}{mode[:7]} changes 'src/b.py'", f"{AFTER}{head(repo)[:7]} changes 'src/a.py'"]


def test_an_attribute_the_base_brings_did_not_settle_the_merge_that_brings_it(repo):
    close(repo)
    on(repo, "main", {**MOVES, ".gitattributes": "*.py merge=union\n"}, "chore: join both sides")
    sha = merge(repo, resolved={"src/a.py": "a = 2\na = 3\n"})
    assert said(repo) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/a.py'"]


def test_a_closing_and_work_after_it_are_seen_when_the_states_folder_then_moves(repo):
    close(repo)
    sha = put(repo, MOVES, "fix: one more thing")
    git(repo, "mv", "state", "kept")
    put(repo, {"notch.toml": '[paths]\nstate = "kept"\n'}, "chore: move the states")
    assert f"{AFTER.replace('state/', 'kept/')}{sha[:7]} changes 'src/a.py'" in said(repo)


def test_a_state_left_in_the_folder_the_states_moved_from_closes_nothing(repo):
    close(repo)
    put(repo, {"notch.toml": '[paths]\nstate = "kept"\n', "kept/N8.toml": STATE.format(closing="")}, "chore: move the states")
    assert after(repo) == (0, 0, [])


def test_a_project_in_a_folder_named_as_an_option_is_judged(tmp_path):
    top = begun(tmp_path / "repo", at="-r/")
    put(top, {"-r/notch.toml": '[paths]\nstate = "-t"\n'}, "chore: settle")
    put(top, {"-r/-t/N7.toml": closed(head(top))}, "chore: close it")
    assert after(top / "-r") == (1, 0, [])


def test_in_a_folder_apart_no_file_of_the_system_says_anything_to_git(repo, tmp_path, monkeypatch):
    """A test cannot write the system's own files, so it reads what git is told of them."""
    told = []
    monkeypatch.setattr(repos.subprocess, "run", lambda *args, env, **how: told.append(env))
    repos.git(tmp_path, "version", apart="")
    assert {"GIT_CONFIG_NOSYSTEM": "1", "GIT_ATTR_NOSYSTEM": "1"}.items() <= told[0].items()


def test_a_state_that_is_a_link_in_the_base_too_is_not_the_ranges(repo):
    git(repo, "switch", "-q", "main")
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob(repo, 'N7.toml')},state/N9.toml")
    git(repo, "commit", "-q", "-m", "chore: a state that is a link")
    git(repo, "reset", "-q", "--hard")
    git(repo, "switch", "-q", "work")
    merge(repo)
    close(repo)
    assert after(repo) == (1, 0, [])


def test_a_repository_of_longer_hashes_is_judged(tmp_path, monkeypatch):
    monkeypatch.setitem(ENV, "GIT_DEFAULT_HASH", "sha256")
    root = begun(tmp_path / "repo")
    assert len(head(root)) == 64
    close(root, sha=head(root)[:40])
    assert after(root) == (1, 0, [])
    sha = put(root, MOVES, "fix: one more thing")
    assert said(root) == [f"{AFTER}{sha[:7]} changes 'src/a.py'"]


def test_a_side_a_partial_clone_lacks_is_refused_with_nothing_fetched(repo, tmp_path):
    """A hash the clone has not, as the base's tip given by hand: git would fetch it, and write it in the project."""
    close(repo)
    git(repo, "config", "uploadpack.allowFilter", "true")
    git(tmp_path, "clone", "-q", "--filter=blob:none", "--branch", "work", f"file://{repo}", "partial")
    base, part, ran = on(repo, "main", MOVES, "feat: main moves"), tmp_path / "partial", tmp_path / "ran"
    (tmp_path / "pack").write_text(f'#!/bin/sh\ntouch {ran.as_posix()}\nexec git-upload-pack "$@"\n', encoding="utf-8", newline="\n")
    (tmp_path / "pack").chmod(0o755)
    git(part, "config", "remote.origin.uploadpack", (tmp_path / "pack").as_posix())
    git(part, "config", "protocol.file.allow", "always")
    before = files(part)
    assert "names no one commit" in refusal(part, f"{base}..HEAD") and files(part) == before and not ran.exists()
    subprocess.run(["git", "-C", str(part), "cat-file", "-e", base], env=ENV, capture_output=True)
    assert ran.exists()


@pytest.mark.parametrize("where", [".git/tmp", "src"])
def test_a_temporary_folder_in_the_git_of_a_root_below_its_top_is_a_refusal(tmp_path, monkeypatch, where):
    """One beside the root, in the files its repository holds, is no folder of the project: a home folder may be a
    repository, and the system's temporary folder is then in it."""
    top = begun(tmp_path / "repo", at="proj/")
    put(top, {"proj/state/N7.toml": closed(head(top)), "proj/pages/P.md": "closed\n"}, "chore: close it")
    (top / where).mkdir(exist_ok=True)
    monkeypatch.setattr(tempfile, "tempdir", str(top / where))
    if where == "src":
        assert after(top / "proj") == (1, 0, []) and not git(top, "status", "--porcelain")
    else:
        assert "inside the project" in refusal(top / "proj")


def test_a_temporary_folder_in_the_git_of_a_linked_work_tree_is_a_refusal(repo, tmp_path, monkeypatch):
    git(repo, "worktree", "add", "-q", "--detach", str(tmp_path / "linked"), "work")
    (repo / ".git" / "tmp").mkdir()
    monkeypatch.setattr(tempfile, "tempdir", str(repo / ".git" / "tmp"))
    assert "inside the project" in refusal(tmp_path / "linked")


def behind(monkeypatch):
    """The commits that follow are made by a machine whose clock is years behind."""
    for name in ("GIT_AUTHOR_DATE", "GIT_COMMITTER_DATE"):
        monkeypatch.setitem(ENV, name, "2001-01-01T00:00:00 +0000")


def test_a_clock_that_was_behind_loses_no_commit_and_blames_none_of_the_bases(repo, monkeypatch):
    """Git leaves out what a commit reaches by the commits' dates, a few at a time: the pages are as many as it takes
    to stop before the commit the closing names."""
    named = head(repo)
    behind(monkeypatch)
    close(repo)
    for n in range(8):
        put(repo, {"pages/P.md": f"{n}\n"}, "chore: draw it again")
    assert after(repo) == (1, 0, [])
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--ff-only", named)
    for n in range(8):
        put(repo, {"src/b.py": f"b = {n}\n"}, "feat: main moves")
    git(repo, "switch", "-q", "work")
    assert after(repo) == (1, 0, [])
    sha = put(repo, MOVES, "fix: one more thing")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes 'src/a.py'"]


@pytest.mark.parametrize("back", [False, True])
def test_a_closing_written_over_another_is_found_though_a_clock_was_behind(repo, monkeypatch, back):
    """A side of a newer date is merged, and git lists by date the first closing before what came after it."""
    named = head(repo)
    close(repo)
    git(repo, "switch", "-q", "-c", "side")
    put(repo, {"pages/Q.md": "1\n"}, "chore: draw another")
    git(repo, "switch", "-q", "work")
    behind(monkeypatch)
    put(repo, {"pages/P.md": "2\n"}, "chore: draw it again")
    close(repo)
    if back:
        close(repo, sha=named)
    merge(repo, other="side")
    assert said(repo) == [OVER]


def test_a_closing_of_a_base_whose_clock_was_behind_is_not_the_ranges(repo, monkeypatch):
    close(repo)
    git(repo, "branch", "-f", "main", "work")
    behind(monkeypatch)
    for n in range(8):
        on(repo, "main", {"src/b.py": f"b = {n}\n"}, "feat: main moves")
    put(repo, MOVES, "feat: more work")
    assert after(repo) == (0, 0, [])


@pytest.mark.parametrize("where", ["the head", "a commit before", "the base"])
def test_a_number_of_too_many_digits_among_the_commits_names_none(repo, where):
    """TOML reads one in hexadecimal, of any length, and Python writes none of that length."""
    broken = f"[closed]\ncommits = [0x{'f' * 5000}]\n"
    if where == "the base":
        on(repo, "main", {"state/X1.toml": broken}, "chore: a closing of no shape")
        merge(repo)
    if where == "a commit before":
        put(repo, {"state/N7.toml": broken}, "chore: a closing of no shape")
    close(repo)
    if where == "the head":
        put(repo, {"state/N7.toml": broken}, "chore: a closing of no shape")
        assert "the state of N7 at the range's head does not read" in refusal(repo)
    else:
        assert after(repo) == (1, 0, [])


def test_an_item_renamed_after_a_squash_lost_its_commit_closes_on_the_commit_that_renames_it(repo):
    on(repo, "main", {"state/N7.toml": closed("0" * 40)}, "chore: a closing whose commit a squash lost")
    git(repo, "switch", "-q", "-C", "work", "main")
    git(repo, "mv", "state/N7.toml", "state/N9.toml")
    close(repo, sha=put(repo, {"roadmap/a.toml": ROADMAP.replace("N7", "N9")}, "docs: give it another id"), item="N9")
    assert after(repo) == (1, 0, [])


def test_a_closing_the_range_wrote_is_its_own_under_another_id_too(repo):
    close(repo)
    git(repo, "mv", "state/N7.toml", "state/N9.toml")
    put(repo, MOVES, "fix: rename the item, and one more thing")
    close(repo, item="N9")
    assert said(repo) == [OVER.replace("N7", "N9")]


def test_a_project_in_a_folder_whose_name_is_no_utf_8_is_judged(tmp_path):
    try:
        root = tmp_path / os.fsdecode(b"caf\xe9")
        root.mkdir()
    except (OSError, UnicodeError):
        pytest.skip("this system takes no such name")
    close(begun(root / "repo"))
    assert after(root / "repo") == (1, 0, [])


def test_a_project_in_a_folder_the_locale_has_no_letters_for_is_judged(tmp_path):
    root = begun(tmp_path / "\u65e5\u672c")
    close(root)
    env = ENV | {"LC_ALL": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}
    done = subprocess.run([sys.executable, "-m", "aidd_notch", "closings", "main..work"], cwd=root, env=env,
                          capture_output=True)
    assert (done.returncode, done.stdout.splitlines()) == (0, [b"Judged: state/N7.toml.", b"No finding."]), done.stderr


def test_a_git_that_does_not_say_whether_the_clone_is_shallow_is_not_said_to_be_one(repo, monkeypatch):
    close(repo)
    answering(monkeypatch, "--is-shallow-repository", "")
    assert refusal(repo) == "nothing is judged: git does not say whether this clone is shallow"
