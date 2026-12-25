"""What `closings` finds after the commit a closing names, on a repository of real merges: a commit of work, a merge
resolved by hand, a merge of something else than the base, and a closing written over another; and what it lets by: a
merge git makes alone, the pages, the states, and the closing's own commit."""
import pytest
from closings_repo import (AFTER, AT, CLOSING, MOVES, STATE, after, blob, close, closed, codes, head, landed, late, merge, on,  # noqa: F401
                        put, refusal, reopen, repo, said)
from conftest import git
from pr_repo import ROADMAP
from two import declare

OVER = AT + "was written over another closing, to name a commit of the range"
TICKS = STATE.format(closing='2 = { on = "2026-12-01", by = "agent", mark = "00000000" }\n')


def test_a_closing_with_nothing_after_it_is_judged_and_no_finding(repo):
    close(repo)
    assert after(repo) == (1, 0, [])


def test_a_clean_merge_of_the_base_is_no_finding(repo):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    merge(repo)
    assert after(repo) == (1, 0, [])


def test_a_commit_of_pages_alone_is_no_finding(repo):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    merge(repo)
    put(repo, {"pages/P.md": "drawn again\n", "pages/items/N7.md": "a new page\n"}, "chore: draw the pages again")
    assert after(repo) == (1, 0, [])


def test_a_merge_that_conflicts_only_in_the_pages_is_no_finding(repo):
    close(repo)
    on(repo, "main", {"pages/P.md": "main's page\n", "src/b.py": "b = 2\n"}, "feat: main moves")
    merge(repo, resolved={"pages/P.md": "both\n"})
    assert said(repo) == []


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


def test_a_merge_resolved_by_hand_is_found(repo):
    close(repo)
    on(repo, "main", MOVES, "feat: main moves")
    sha = merge(repo, resolved={"src/a.py": "a = 2 + 3\n"})
    assert said(repo) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/a.py'"]


def test_a_side_taken_whole_is_found_though_the_tree_is_the_one_git_writes(repo):
    """`main` deletes a file the item changed: git leaves it unmerged and writes it in its tree, as the hand that keeps
    it does."""
    close(repo)
    git(repo, "switch", "-q", "main")
    git(repo, "rm", "-q", "src/a.py")
    git(repo, "commit", "-q", "-m", "feat: main drops a file")
    git(repo, "switch", "-q", "work")
    sha = merge(repo, resolved={"src/a.py": "a = 2\n"})
    assert said(repo) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/a.py'"]


@pytest.mark.parametrize(("strategy", "files", "code"), [
    ("-Xours", MOVES, "merge-after-closing"), ("-Xtheirs", MOVES, "merge-after-closing"),
    ("-sours", {"src/b.py": "b = 2\n"}, "merge-after-closing")])
def test_a_merge_git_was_told_how_to_settle_is_found(repo, strategy, files, code):
    close(repo)
    on(repo, "main", files, "feat: main moves")
    merge(repo, strategy)
    assert codes(repo) == [code]


def test_a_merge_with_a_change_of_its_own_is_found(repo):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
    sha = put(repo, {"src/c.py": "c = 1\n"}, "Merge branch 'main' into work")
    assert said(repo) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in 'src/c.py'"]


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


def test_a_closing_taken_out_and_written_after_the_merge_is_no_finding(repo):
    close(repo)
    on(repo, "main", MOVES, "feat: main moves")
    reopen(repo)
    merge(repo, resolved={"src/a.py": "a = 2 + 3\n", "pages/P.md": "open, merged\n"})
    close(repo)
    assert after(repo) == (1, 0, [])


def test_a_closing_taken_out_and_written_again_after_a_merge_resolved_under_it_is_no_finding(repo):
    close(repo)
    on(repo, "main", MOVES, "feat: main moves")
    merge(repo, resolved={"src/a.py": "a = 2 + 3\n"})
    assert codes(repo) == ["merge-after-closing"]
    reopen(repo)
    close(repo)
    assert said(repo) == []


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


def test_a_merge_resolved_by_hand_in_a_card_is_found_as_any(repo):
    on(repo, "main", {"cards/N7.toml": "main = 1\n"}, "docs: main writes the card")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge branch 'main' into work", "main")
    put(repo, {"cards/N7.toml": "work = 1\n"}, "docs: the branch writes the card")
    close(repo)
    on(repo, "main", {"cards/N7.toml": "main = 2\n"}, "docs: main writes the card again")
    sha = merge(repo, resolved={"cards/N7.toml": "work = 1\nmain = 2\n"})
    assert said(repo) == [f"{AFTER}{sha[:7]} is not the merge git makes alone, in "
                          "'cards/N7.toml'"]


def test_a_file_moved_into_the_pages_is_still_a_file_taken_from_its_place(repo):
    close(repo)
    git(repo, "mv", "src/b.py", "pages/b.md")
    git(repo, "commit", "-q", "-m", "fix: move it")
    assert said(repo) == [f"{AFTER}{head(repo)[:7]} changes 'src/b.py'"]


def test_a_link_a_merge_of_the_base_brings_under_the_pages_is_no_page(repo):
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
    git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob(repo, '../src')},pages/lib")
    git(repo, "commit", "-q", "-m", "Merge branch 'main' into work")
    assert said(repo) == [f"{AFTER}{head(repo)[:7]} is not the merge git makes alone, in 'pages/lib'"]


def test_a_link_or_a_submodule_is_no_page_and_no_state(repo):
    """Brought in or taken out after a closing, neither is the tool's; and a state that is one at the head could hide
    a closing, whatever its text reads as."""
    close(repo)
    for where in ("pages/sub", "state/S1.toml"):
        git(repo, "update-index", "--add", "--cacheinfo", f"160000,{head(repo, 'main')},{where}")
    for where in ("pages/lib", "state/N8.toml"):
        git(repo, "update-index", "--add", "--cacheinfo", f"120000,{blob(repo, 'a=1')},{where}")
    git(repo, "commit", "-q", "-m", "chore: two submodules and two links")
    assert "is a link or a submodule's, and could hide a closing: N8, S1" in refusal(repo)
    git(repo, "rm", "-q", "--cached", "pages/sub", "state/S1.toml", "pages/lib", "state/N8.toml")
    git(repo, "commit", "-q", "-m", "chore: take them out")
    lines = said(repo)
    assert len(lines) == 2 and all(line.endswith("changes 'pages/lib, pages/sub, state/N8.toml, state/S1.toml'")
                                   for line in lines), lines


def test_a_closing_written_over_another_is_found(repo):
    close(repo)
    on(repo, "main", MOVES, "feat: main moves")
    close(repo, sha=merge(repo, resolved={"src/a.py": "a = 2 + 3\n"}))
    assert after(repo) == (1, 0, [OVER])


def test_a_closing_written_over_another_to_name_work_that_came_after_is_found(repo):
    close(repo, sha=late(repo))
    assert said(repo) == [OVER]


def test_a_closing_written_over_another_to_name_a_commit_of_the_base_is_no_finding(repo):
    close(repo)
    close(repo, sha=landed(repo))
    assert after(repo) == (1, 0, [])


def test_a_closing_recorded_again_with_the_commit_it_named_is_not_one_written_over_another(repo):
    """As `close --again` settles a correction."""
    close(repo)
    close(repo, sha=head(repo, "HEAD~1"), mark="22222222")
    assert after(repo) == (1, 0, [])


def test_a_closing_taken_out_after_it_was_written_over_another_is_judged_anew(repo):
    close(repo, sha=late(repo))
    assert said(repo) == [OVER]
    reopen(repo)
    close(repo)
    assert after(repo) == (1, 0, [])


def test_a_merge_made_the_other_way_round_hides_no_closing_written_over_another(repo):
    close(repo)
    on(repo, "main", {**MOVES, "src/b.py": "b = 2\n"}, "feat: main moves")
    close(repo, sha=merge(repo, resolved={"src/a.py": "a = 2 + 3\n"}))
    on(repo, "main", {"src/b.py": "b = 3\n"}, "feat: main moves again")
    git(repo, "switch", "-q", "--detach", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge branch 'work'", "work")
    git(repo, "switch", "-q", "-C", "work")
    assert said(repo) == [OVER]


def shut(repo):
    """Another item's state on `main`, merged into the branch and closed there by a first closing; its text."""
    on(repo, "main", {"state/N3.toml": TICKS}, "chore: tick another item")
    text = TICKS + CLOSING.format(mark="11111111", sha=merge(repo))
    put(repo, {"state/N3.toml": text}, "chore: close it")
    return text


def ticked(repo, day):
    """`main` writes a tick of that state again: a change git merges alone with the branch's closing."""
    on(repo, "main", {"state/N3.toml": TICKS.replace('1 = { on = "2026-12-01"', f'1 = {{ on = "2026-11-{day}"')},
       "chore: tick it again")


def again(repo, text, sha, message="chore: close it again"):
    """The closing written over the one the state holds, to name another commit."""
    now = (repo / "state/N3.toml").read_text(encoding="utf-8")
    return put(repo, {"state/N3.toml": now.replace(text[-43:], f'{sha}"]\n')}, message)


N3 = OVER.replace("N7", "N3")


def test_a_merge_of_the_base_that_changed_the_state_wrote_no_closing(repo):
    """`main` changed the state while the branch closed it, and git merged both: the closing is still the branch's
    first one. One written over it is seen behind such a merge too."""
    text = shut(repo)
    ticked(repo, 30)
    merge(repo)
    assert after(repo) == (1, 0, [])
    again(repo, text, head(repo))
    ticked(repo, 29)
    merge(repo)
    assert said(repo) == [N3]


def test_a_merge_of_the_base_that_writes_the_closing_again_is_one_written_over_another(repo):
    text = shut(repo)
    work = put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    ticked(repo, 30)
    git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
    sha = again(repo, text, work, "Merge branch 'main' into work")
    assert said(repo) == [N3, f"{AFTER.replace('N7', 'N3')}{sha[:7]} is not the merge git makes alone, in 'state/N3.toml'"]


def test_a_closing_written_over_another_is_seen_behind_a_merge_by_its_second_parent(repo):
    """The branch merged into `main`, the other way round, after `main` changed the same state: the closing came by
    the merge's second parent."""
    text = shut(repo)
    again(repo, text, head(repo))
    ticked(repo, 30)
    git(repo, "switch", "-q", "--detach", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge branch 'work'", "work")
    git(repo, "switch", "-q", "-C", "work")
    assert said(repo) == [N3]


def test_a_closing_the_base_had_may_be_corrected_with_another_commit(repo):
    """Its proof moved after the merge, and `close --again --commit` names the commit that holds it now: the work was
    attested before, and what comes after the commit named now is found as ever. Twice in a range, it is not that."""
    close(repo)
    landed(repo)
    moved = put(repo, {"src/moved.py": "a = 2\n"}, "refactor: move the proof")
    close(repo, sha=moved)
    assert after(repo) == (1, 0, [])
    sha = put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    assert said(repo) == [f"{AFTER}{sha[:7]} changes 'src/a.py'"]
    close(repo, sha=sha)
    assert said(repo) == [OVER]


def test_a_closing_the_base_had_on_a_commit_a_squash_lost_may_be_corrected(repo):
    on(repo, "main", {"state/N7.toml": closed("0" * 40)}, "chore: a closing whose commit a squash lost")
    git(repo, "switch", "-q", "-C", "work", "main")
    close(repo, sha=put(repo, {"src/moved.py": "a = 2\n"}, "refactor: move the proof"))
    assert after(repo) == (1, 0, [])


def test_one_commit_by_two_hashes_and_another_repositorys_corrected_take_no_place(repo):
    declare(repo, {"repo": ".", "lib": "../lib"})
    sha = put(repo, {}, "chore: two repositories")
    text = closed(sha[:7]).replace('"]\n', '", "lib@1111111"]\n')
    put(repo, {"state/N7.toml": text}, "chore: close it")
    put(repo, {"state/N7.toml": text.replace(sha[:7], sha)}, "chore: the whole hash")
    put(repo, {"state/N7.toml": text.replace(sha[:7], sha).replace("1111111", "2222222")}, "chore: the other's commit")
    assert after(repo) == (1, 0, [])
