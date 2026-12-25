"""What `closings` finds after the commit a closing names, on a repository of real merges: a commit of work, and the
work a merge of something else than the base brings; and what it lets by: the pages, the states, and the closing's own commit."""
import pytest
from closings_repo import (AFTER, MOVES, STATE, after, blob, close, codes, head, landed, late, merge, on,  # noqa: F401
                        put, refusal, reopen, repo, said)
from conftest import git
from pr_repo import ROADMAP



def test_a_closing_with_nothing_after_it_is_judged_and_no_finding(repo):
    close(repo)
    assert after(repo) == (1, 0, [])


def test_a_commit_of_pages_alone_is_no_finding(repo):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    merge(repo)
    put(repo, {"pages/P.md": "drawn again\n", "pages/items/N7.md": "a new page\n"}, "chore: draw the pages again")
    assert after(repo) == (1, 0, [])


def test_work_after_a_closing_is_found(repo):
    close(repo)
    sha = put(repo, {"src/a.py": "a = 4\n", "tests/t.py": "t = 1\n"}, "fix: one more thing")
    assert after(repo) == (1, 0, [f"{AFTER}{sha[:7]} changes 'src/a.py, tests/t.py'"])


def test_a_closing_apart_after_an_early_merge_takes_no_work(repo):
    """It names the merge, which the base has, and comes with nothing else: a fix beside it is in no closing."""
    close(repo, sha=landed(repo))
    assert after(repo) == (1, 0, [])
    sha = put(repo, {"src/b.py": "b = 7\n"}, "fix: slip a change in")
    assert after(repo) == (1, 0, [f"{AFTER}{sha[:7]} changes 'src/b.py'"])


def test_the_work_a_merge_of_another_branch_brings_is_found(repo):
    close(repo)
    git(repo, "switch", "-q", "-c", "side", "main")
    side = put(repo, {"src/b.py": "b = 5\n"}, "feat: a side branch")
    git(repo, "switch", "-q", "work")
    merge(repo, other="side")
    assert said(repo) == [f"{AFTER}{side[:7]} changes 'src/b.py'"]


def test_a_merge_of_the_branch_into_the_base_hides_nothing(repo):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    git(repo, "switch", "-q", "--detach", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge branch 'work'", "work")
    git(repo, "switch", "-q", "-C", "work")
    assert said(repo) == []
    sha = put(repo, {"src/c.py": "c = 1\n"}, "fix: one more thing")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes 'src/c.py'"]


def test_a_merge_of_more_than_two_is_found(repo):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    git(repo, "switch", "-q", "-c", "side", "main~1")
    put(repo, {"src/c.py": "c = 1\n"}, "feat: a side branch")
    git(repo, "switch", "-q", "work")
    git(repo, "merge", "-q", "-m", "Merge branches 'main' and 'side' into work", "main", "side")
    assert f"{AFTER}{head(repo)[:7]} changes 'src/b.py, src/c.py'" in said(repo)


def test_a_history_of_its_own_merged_after_a_closing_is_found(repo):
    close(repo)
    git(repo, "switch", "-q", "--orphan", "apart")
    apart = put(repo, {"src/z.py": "z = 1\n"}, "feat: a history of its own")
    git(repo, "switch", "-q", "work")
    git(repo, "merge", "-q", "--allow-unrelated-histories", "-m", "Merge branch 'apart' into work", "apart")
    assert f"{AFTER}{apart[:7]} changes 'src/z.py'" in said(repo)


def test_a_fix_after_a_merged_closing_closes_again_and_takes_nothing_after(repo):
    close(repo)
    landed(repo)
    reopen(repo)
    put(repo, {"src/a.py": "a = 2  # fixed\n"}, "fix: mend it")
    close(repo)
    assert after(repo) == (1, 0, [])
    put(repo, {"src/a.py": "a = 2  # fixed twice\n"}, "fix: mend it again")
    assert codes(repo) == ["work-after-closing"]


@pytest.mark.parametrize("folder", ["roadmap/a.toml", "cards/N7.toml", "pages2/P.md", "pages/.hidden/x.py"])
def test_a_commit_that_changes_the_roadmap_a_card_or_what_check_does_not_hold_of_the_pages_is_found(repo, folder):
    close(repo)
    sha = put(repo, {folder: ROADMAP + "# a note\n", "pages/P.md": "drawn\n"}, "docs: note it")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes '{folder}'"]


@pytest.mark.parametrize("name", ["state/more.py", "state/.h/N7.toml", "state/sub/N7.toml", "state/.N7.toml",
                                  "examples/shelf/state/B1.toml"])
def test_only_a_state_as_the_tool_reads_one_may_follow_a_closing(repo, name):
    close(repo)
    sha = put(repo, {name: "x = 1\n"}, "fix: one more thing")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes '{name}'"]


def test_a_tick_of_another_item_may_follow_a_closing(repo):
    close(repo)
    put(repo, {"state/N8.toml": STATE.format(closing=""), "pages/P.md": "N8 ticked\n"}, "chore: tick another item")
    assert said(repo) == []


def test_a_file_moved_into_the_pages_is_still_a_file_taken_from_its_place(repo):
    close(repo)
    git(repo, "mv", "src/b.py", "pages/b.md")
    git(repo, "commit", "-q", "-m", "fix: move it")
    assert said(repo) == [f"{AFTER}{head(repo)[:7]} changes 'src/b.py'"]
