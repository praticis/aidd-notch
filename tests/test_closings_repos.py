"""Whose commit a closing names, and where the project is in its repository: a closing of another repository alone is
counted and not judged; the folders are those `notch.toml` gives; the whole repository counts, from a root below its
top too; and a user's settings, or a name a commit chose, change no answer."""
import shutil
import sys

import pytest
from closings_repo import (AFTER, STATE, after, begun, blob, close, closed, head, late, merge, on, plant, put, repo,  # noqa: F401
                        said)
from conftest import EXAMPLE, git
from test_ignored import PROGRAMS
from two import declare

LIB = "0123456789abcdef0123456789abcdef01234567"


def declared(root, repos):
    """A `notch.toml` with each repository given, committed: a later commit that brought it would come after a closing."""
    declare(root, repos)
    return put(root, {}, "chore: declare the repositories")


def test_a_closing_of_another_repository_alone_is_counted(repo):
    """The root's git holds none of its commits: what follows them is in another history. The work after it in the
    root's repository is judged by no closing."""
    declared(repo, {"repo": ".", "lib": "../lib"})
    put(repo, {"state/N7.toml": closed(LIB, repo="lib")}, "chore: close it")
    put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    assert after(repo) == (0, 1, [])


def test_a_closing_of_two_repositories_is_judged_by_the_roots_commit(repo):
    declared(repo, {"repo": ".", "lib": "../lib"})
    text = closed(head(repo)).replace('"]\n', f'", "lib@{LIB}"]\n')
    put(repo, {"state/N7.toml": text}, "chore: close it")
    assert after(repo) == (1, 0, [])
    sha = put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    assert after(repo) == (1, 0, [f"{AFTER}{sha[:7]} changes 'src/a.py'"])


def test_one_closing_judged_and_one_left_are_each_counted(repo):
    declared(repo, {"repo": ".", "lib": "../lib"})
    put(repo, {"state/N8.toml": closed(LIB, repo="lib")}, "chore: close another item")
    close(repo)
    assert after(repo) == (1, 1, [])


@pytest.mark.parametrize("repos", [{}, {"lib": "../lib"}])
def test_a_commit_of_a_repository_that_is_declared_nowhere_is_the_roots(repo, repos):
    """As a closing asks git of it: with no repository declared, the only one; and one `notch.toml` does not place is
    asked of the root's git."""
    declared(repo, repos)
    late(repo)
    assert after(repo)[:2] == (1, 0) and len(said(repo)) == 1


def test_the_folders_are_those_notch_toml_gives(repo):
    """A state and a page under today's names are files as any other, once `notch.toml` gives other folders."""
    on(repo, "main", {"notch.toml": '[paths]\nstate = "kept/st"\npages = "drawn"\n'}, "chore: other folders")
    merge(repo)
    put(repo, {"state/N7.toml": closed(head(repo))}, "chore: a closing where no state is")
    assert after(repo) == (0, 0, [])
    named = head(repo)
    put(repo, {"kept/st/N7.toml": closed(named), "drawn/P.md": "closed\n"}, "chore: close it")
    put(repo, {"drawn/items/P.md": "drawn again\n", "kept/st/N8.toml": STATE.format(closing="")}, "chore: a page, a tick")
    assert after(repo) == (1, 0, [])
    sha = put(repo, {"pages/P.md": "no page\n", "state/N8.toml": "x = 1\n"}, "chore: a page and a state that are none")
    assert said(repo) == [f"kept/st/N7.toml: closed: after the commit it names, {sha[:7]} changes 'pages/P.md, "
                          "state/N8.toml'"]


def test_the_whole_repository_counts_from_a_root_below_its_top(tmp_path):
    """The project is a folder of its repository: its states and its pages are its own folder's, and what a commit
    changes anywhere else in the repository came after the closing too. Whatever a user's `diff.relative` says."""
    top = begun(tmp_path / "repo", at="proj/")
    root = top / "proj"
    git(top, "config", "diff.relative", "true")
    named = head(top)
    put(top, {"proj/state/N7.toml": closed(named), "proj/pages/P.md": "closed\n"}, "chore: close it")
    assert after(root) == (1, 0, [])
    first = put(top, {"src/a.py": "a = 4\n"}, "fix: one more thing, outside the project")
    second = put(top, {"pages/P.md": "no page of the project\n", "state/N7.toml": "x = 1\n"}, "chore: the top's own")
    third = put(top, {"proj/src/c.py": "c = 1\n", "proj/pages/P.md": "drawn\n"}, "fix: and one inside it")
    assert after(root) == (1, 0, [f"{AFTER}{first[:7]} changes 'src/a.py'",
                                  f"{AFTER}{second[:7]} changes 'pages/P.md, state/N7.toml'",
                                  f"{AFTER}{third[:7]} changes 'proj/src/c.py'"])
    on(top, "main", {"src/b.py": "b = 2\n", "proj/pages/P.md": "main's page\n"}, "feat: main moves")
    put(top, {"proj/state/N7.toml": STATE.format(closing="")}, "chore: reopen it")
    put(top, {"proj/state/N7.toml": closed(head(top)), "proj/pages/P.md": "closed again\n"}, "chore: close it")
    merge(top, resolved={"proj/pages/P.md": "both\n"})
    assert after(root) == (1, 0, [])
    on(top, "main", {"src/a.py": "a = 9\n"}, "feat: main moves, on the same line")
    sha = merge(top, resolved={"src/a.py": "a = 4 + 9\n"})
    assert said(root) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/a.py'"]


@pytest.mark.skipif(sys.platform == "win32", reason="a folder's name takes no colon there")
def test_a_repository_in_a_folder_whose_name_holds_a_colon_is_judged(tmp_path):
    """Git parts the folders of objects it is given by that sign: the repository's own is given in quotes."""
    root = begun(tmp_path / 'a:b "c"')
    close(root)
    on(root, "main", {"src/a.py": "a = 3\n", "src/b.py": "b = 2\n"}, "feat: main moves")
    reopened = put(root, {"state/N7.toml": STATE.format(closing="")}, "chore: reopen it")
    assert reopened and after(root) == (0, 0, [])
    close(root)
    sha = merge(root, resolved={"src/a.py": "a = 2 + 3\n"})
    assert said(root) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/a.py'"]


@pytest.mark.parametrize("setting", ["GIT_LITERAL_PATHSPECS", "GIT_ICASE_PATHSPECS", "GIT_GLOB_PATHSPECS"])
def test_a_users_settings_for_pathspecs_change_no_answer(repo, monkeypatch, setting):
    close(repo)
    on(repo, "main", {"src/a.py": "a = 3\n", "pages/P.md": "main's page\n"}, "feat: main moves")
    sha = merge(repo, resolved={"src/a.py": "a = 2 + 3\n", "pages/P.md": "both\n"})
    monkeypatch.setenv(setting, "1")
    assert said(repo) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/a.py'"]
    close(repo, sha=sha)
    assert "was written over another closing" in said(repo)[0]


@pytest.mark.parametrize("setting", ["GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_DIR"])
def test_a_git_sent_elsewhere_by_its_environment_still_answers_for_the_root(repo, monkeypatch, tmp_path, setting):
    close(repo)
    on(repo, "main", {"src/a.py": "a = 3\n"}, "feat: main moves")
    merge(repo, resolved={"src/a.py": "a = 2 + 3\n"})
    monkeypatch.setenv(setting, str(tmp_path / "elsewhere"))
    assert len(said(repo)) == 1 and not (tmp_path / "elsewhere").exists()


def test_asking_git_of_a_range_runs_no_program(repo, tmp_path):
    """A repository whose settings name a program at each place git takes one, and whose attributes ask for it at each
    file: a closing, work after it and a merge of a file both sides changed are judged with none of them run."""
    ran, spy = tmp_path / "ran", tmp_path / "spy"
    spy.write_text(f'#!/bin/sh\necho "$0 $*" >> {ran}\ncat\n', encoding="utf-8")
    spy.chmod(0o755)
    put(repo, {".gitattributes": "* filter=own diff=own merge=own\n"}, "chore: ask for a program at each file")
    both = "x = {}\n\n\n\n\ny = {}\n"
    on(repo, "main", {"src/both.py": both.format(1, 1)}, "feat: a file")
    merge(repo)
    put(repo, {"src/both.py": both.format(2, 1)}, "feat: one end of it")
    work = late(repo)
    on(repo, "main", {"src/both.py": both.format(1, 2)}, "feat: main moves, at the other end")
    merge(repo)
    for key in [*PROGRAMS, "alias.diff-tree", "alias.merge-tree", "alias.rev-list", "alias.merge-base"]:
        git(repo, "config", key, f"!{spy}" if key.startswith("alias.") else str(spy))
    (repo / ".git" / "hooks").mkdir(exist_ok=True)
    for hook in ("post-index-change", "reference-transaction"):
        (repo / ".git" / "hooks" / hook).write_text(spy.read_text(encoding="utf-8"), encoding="utf-8")
        (repo / ".git" / "hooks" / hook).chmod(0o755)
    git(repo, "status", "--short")
    assert ran.exists()
    ran.unlink()
    assert said(repo) == [f"{AFTER}{work[:7]} changes 'src/a.py'"]
    assert not ran.exists(), ran.read_text(encoding="utf-8")


def test_a_folder_that_is_the_pages_but_for_its_case_is_not_the_pages(repo, monkeypatch):
    close(repo)
    git(repo, "update-index", "--add", "--cacheinfo", f"100644,{blob(repo, 'a = 4')},Pages/evil.py")
    git(repo, "commit", "-q", "-m", "fix: one more thing")
    monkeypatch.setenv("GIT_ICASE_PATHSPECS", "1")
    assert said(repo) == [f"{AFTER}{head(repo)[:7]} changes 'Pages/evil.py'"]


def test_a_submodule_moved_after_a_closing_is_seen_whatever_gitmodules_says(repo):
    first, second = head(repo, "main"), head(repo)
    put(repo, {".gitmodules": '[submodule "sub"]\n\tpath = sub\n\turl = ./sub\n\tignore = all\n'}, "chore: a submodule")
    git(repo, "update-index", "--add", "--cacheinfo", f"160000,{first},sub")
    git(repo, "commit", "-q", "-m", "chore: pin the submodule")
    (repo / "sub").mkdir()
    close(repo)
    git(repo, "update-index", "--cacheinfo", f"160000,{second},sub")
    git(repo, "commit", "-q", "-m", "chore: move the submodule")
    assert said(repo) == [f"{AFTER}{head(repo)[:7]} changes 'sub'"]


def test_a_name_a_commit_chose_is_said_in_ascii_on_its_line(repo):
    close(repo)
    plant(repo, b"src/a b.py", "a = 4\n")
    plant(repo, "src/\u65e5\u672c.py".encode(), "a = 4\n")
    plant(repo, b"src/\n::error::said.py", "a = 4\n")
    plant(repo, b"src/\xff.py", "a = 4\n")
    git(repo, "commit", "-q", "-m", "fix: one more thing")
    assert said(repo) == [f"{AFTER}{head(repo)[:7]} changes "
                          "'src/\\n::error::said.py, src/a b.py, src/\\u65e5\\u672c.py, src/\\udcff.py'"]


def test_a_file_named_as_a_revision_is_no_revision(repo):
    close(repo)
    name = head(repo, "main")
    sha = put(repo, {name: "x\n", "--": "x\n", "-r": "x\n"}, "fix: one more thing")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes '--, -r, {name}'"]


@pytest.mark.parametrize("name", [b"state/\xff.toml", b"state/n7.toml", b"state/x\n::error::said.toml"])
def test_a_file_whose_name_is_no_items_is_no_state(repo, name):
    """`check` finds it, and no item closes by it: after a closing it is a file as any, and its name is said escaped."""
    named = close(repo)
    plant(repo, name, closed(named))
    git(repo, "commit", "-q", "-m", "chore: a file")
    judged, rest, lines = after(repo)
    assert (judged, rest, len(lines)) == (1, 0, 1) and lines[0].isascii() and "\n" not in lines[0], lines


def test_the_folders_are_those_of_the_ranges_two_ends(repo):
    """`main` moved the states, and the branch is behind it: in CI the disk has the test merge, with the folder of
    `main`, and the branch's closing is in the other. And a range that moves them writes no closing of the base's anew,
    though the commit of one was lost to a squash."""
    late(repo)
    git(repo, "switch", "-q", "main")
    put(repo, {"state/X1.toml": closed("0" * 40)}, "chore: a closing a squash lost the commit of")
    git(repo, "switch", "-q", "-c", "moves")
    put(repo, {"notch.toml": '[paths]\nstate = "st"\n'}, "chore: other folders")
    git(repo, "mv", "state", "st")
    git(repo, "commit", "-q", "-m", "chore: move them")
    assert after(repo, "main..moves") == (0, 0, [])
    git(repo, "switch", "-q", "--detach", "moves")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge work", "work")
    assert (repo / "notch.toml").is_file() and len(after(repo, "HEAD^1..HEAD^2")[2]) == 1


def test_work_in_the_folder_that_held_the_bases_pages_is_no_page(repo):
    """`check` holds only the folder the head's settings give."""
    on(repo, "main", {"notch.toml": '[paths]\npages = "site"\n', "site/P.md": "open\n"}, "chore: other pages")
    merge(repo)
    put(repo, {"notch.toml": '[paths]\npages = "site/plan"\n', "site/plan/P.md": "open\n"}, "chore: a folder in it")
    named = head(repo)
    put(repo, {"state/N7.toml": closed(named), "site/plan/P.md": "closed\n"}, "chore: close it")
    assert after(repo) == (1, 0, [])
    sha = put(repo, {"site/conf.py": "x = 1\n"}, "feat: the site")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes 'site/conf.py'"]


def test_a_user_who_takes_no_bare_repository_is_answered(repo, monkeypatch, tmp_path):
    late(repo)
    (tmp_path / ".gitconfig").write_text("[safe]\n\tbareRepository = explicit\n", encoding="utf-8")
    monkeypatch.setenv("HOME", str(tmp_path))
    monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    assert len(said(repo)) == 1


def test_two_projects_of_a_repository_do_not_let_each_others_states_by(tmp_path):
    """The command knows one root: what the other's closing writes came after this one's. A pull request closes items of
    one project."""
    top = begun(tmp_path / "repo", at="x/")
    put(top, {"y/roadmap/a.toml": "", "y/state/N8.toml": "[done]\n"}, "feat: another project")
    named = head(top)
    put(top, {"x/state/N7.toml": closed(named)}, "chore: close one")
    sha = put(top, {"y/state/N8.toml": closed(named)}, "chore: close the other's")
    assert said(top / "x") == [f"{AFTER}{sha[:7]} changes 'y/state/N8.toml'"]


@pytest.mark.parametrize("where", [".gitconfig", "GIT_CONFIG_COUNT"])
def test_a_merge_program_the_user_names_is_not_run(repo, monkeypatch, tmp_path, where):
    """The commits ask for a program by its name, and only a user's own settings say which it is: with none, git merges
    the file as any other."""
    ran, home = tmp_path / "ran", tmp_path / "home"
    home.mkdir()
    both = "x = {}\n\n\n\n\ny = {}\n"
    on(repo, "main", {".gitattributes": "*.py merge=own\n", "src/both.py": both.format(1, 1)}, "feat: a file")
    merge(repo)
    put(repo, {"src/both.py": both.format(2, 1)}, "feat: one end of it")
    close(repo)
    on(repo, "main", {"src/both.py": both.format(1, 2)}, "feat: main moves, at the other end")
    merge(repo)
    if where == ".gitconfig":
        (home / where).write_text(f'[merge "own"]\n\tdriver = touch {ran}; false\n', encoding="utf-8")
        monkeypatch.setenv("HOME", str(home))
        monkeypatch.delenv("GIT_CONFIG_GLOBAL", raising=False)
    else:
        for name, value in ((where, "1"), ("GIT_CONFIG_KEY_0", "merge.own.driver"),
                            ("GIT_CONFIG_VALUE_0", f"touch {ran}; false")):
            monkeypatch.setenv(name, value)
    assert after(repo) == (1, 0, []) and not ran.exists()


@pytest.mark.parametrize("where", [".gitattributes", ".git/info/attributes", "core.attributesFile", "GIT_ATTR_SOURCE",
                                   ".config/git/attributes"])
def test_an_attribute_no_commit_holds_changes_no_answer(repo, monkeypatch, tmp_path, where):
    """`merge=union` settles by itself a conflict that a hand resolved: only where the commits say so is that git's own
    merge, on whatever machine."""
    close(repo)
    on(repo, "main", {"src/a.py": "a = 3\n"}, "feat: main moves")
    sha = merge(repo, resolved={"src/a.py": "a = 2\na = 3\n"})
    if where == "core.attributesFile":
        (tmp_path / "attributes").write_text("*.py merge=union\n", encoding="utf-8")
        git(repo, "config", where, str(tmp_path / "attributes"))
    elif where == ".config/git/attributes":
        (tmp_path / where).parent.mkdir(parents=True)
        (tmp_path / where).write_text("*.py merge=union\n", encoding="utf-8")
        monkeypatch.setenv("HOME", str(tmp_path))
        monkeypatch.delenv("XDG_CONFIG_HOME", raising=False)
    elif where == "GIT_ATTR_SOURCE":
        (repo / ".gitattributes").write_text("*.py merge=union\n", encoding="utf-8")
        git(repo, "add", ".gitattributes")
        monkeypatch.setenv(where, git(repo, "write-tree").strip())
    else:
        (repo / where).parent.mkdir(exist_ok=True)
        (repo / where).write_text("*.py merge=union\n", encoding="utf-8")
    assert said(repo) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/a.py'"]


def test_an_attribute_the_branch_holds_is_the_one_a_merge_took(repo):
    put(repo, {".gitattributes": "*.py merge=union\n"}, "chore: join both sides")
    close(repo)
    on(repo, "main", {"src/a.py": "a = 3\n"}, "feat: main moves")
    merge(repo)
    assert after(repo) == (1, 0, [])


def test_the_example_of_two_repositories_closes_an_item_and_takes_work_after(tmp_path):
    """The second example, copied to a repository of its own: its folders are not today's, and a closing names a commit of
    each of its two repositories."""
    root = tmp_path / "estante"
    shutil.copytree(EXAMPLE.parent / "estante", root)
    git(root, "init", "-q", "-b", "main")
    put(root, {}, "docs: the example")
    git(root, "switch", "-q", "-c", "work")
    text = (root / "estado/E4-2.toml").read_text(encoding="utf-8")
    put(root, {"estado/E4-2.toml": text.partition("\n[closed]")[0]}, "chore: reopen it")
    named = put(root, {"src/more.py": "more = 1\n"}, "feat: more")
    put(root, {"estado/E4-2.toml": text.replace("7c2a9f4", named)}, "chore: close it")
    assert after(root) == (1, 0, [])
    sha = put(root, {"src/more.py": "more = 2\n"}, "fix: one more thing")
    assert said(root) == [f"estado/E4-2.toml: closed: after the commit it names, {sha[:7]} changes 'src/more.py'"]
