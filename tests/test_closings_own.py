"""Which closings a range writes, one of old work too, and which its head has from the base. And the commit a closing
names: one the head lost is found."""
import hashlib
import itertools
import subprocess

import pytest
from closings_repo import (AFTER, AT, CLOSING, STATE, after, answering, blob, close, closed, codes, head, landed, merge,  # noqa: F401
                        on, put, reopen, repo, said)
from conftest import ENV, git
from pr_repo import ROADMAP
from two import declare

LOST = ("which the range's head does not hold: lost to a rebase, an amend or a force-push, or short for more than one "
        "commit")
OVER = "was written over another closing"


def test_a_closing_the_head_has_from_the_base_is_not_judged(repo):
    """A branch of another item, cut after this one closed and merged."""
    close(repo)
    landed(repo)
    put(repo, {"src/b.py": "b = 9\n"}, "feat: another thing")
    assert after(repo) == (0, 0, [])


def test_a_closing_recorded_again_with_its_commit_is_not_judged(repo):
    named = head(repo)
    close(repo)
    landed(repo)
    put(repo, {"roadmap/a.toml": ROADMAP + "# reworded\n"}, "docs: reword it")
    close(repo, sha=named, mark="22222222")
    put(repo, {"src/b.py": "b = 9\n"}, "feat: another thing")
    assert after(repo) == (0, 0, [])


def test_a_branch_behind_a_closing_the_base_wrote_again_is_not_judged_by_it(repo):
    """The head has the closing from where it left the base, which names another commit now: the range wrote none."""
    close(repo)
    landed(repo)
    put(repo, {"src/b.py": "b = 9\n"}, "feat: another thing")
    git(repo, "switch", "-q", "main")
    reopen(repo)
    close(repo)
    git(repo, "switch", "-q", "work")
    assert after(repo) == (0, 0, [])


@pytest.mark.parametrize("how", ["reverted", "closed", "in one commit", "before", "by a merge"])
def test_a_closing_the_range_took_out_and_put_back_is_judged(repo, how):
    """The state may be, at the head, what it is at the base: the fix is in no closing all the same, wherever it is."""
    named = head(repo)
    close(repo)
    landed(repo)
    state = (repo / "state/N7.toml").read_text(encoding="utf-8")
    reopen(repo)
    git(repo, "revert", "--no-edit", "HEAD")
    assert after(repo) == (1, 0, [])
    git(repo, "reset", "-q", "--hard", "main")
    work, opened = {"src/a.py": "a = 9\n"}, {"state/N7.toml": STATE.format(closing="")}
    if how == "in one commit":
        fix = put(repo, work | opened, "fix: a defect of it")
    elif how == "before":
        fix = put(repo, work, "fix: a defect of it")
        reopen(repo)
    else:
        reopen(repo)
        fix = put(repo, work, "fix: a defect of it")
    if how == "closed":
        close(repo, sha=named)
    elif how == "by a merge":
        on(repo, "main", {"state/N7.toml": state.replace("2026-12-01", "2026-12-03")}, "chore: tick it again")
        merge(repo, resolved={"state/N7.toml": state.replace("2026-12-01", "2026-12-03")})
        assert any(f"{fix[:7]} changes 'src/a.py'" in line for line in said(repo)), said(repo)
        return
    else:
        put(repo, {"state/N7.toml": state}, "chore: put it back")
    assert after(repo) == (1, 0, [f"{AFTER}{fix[:7]} changes 'src/a.py'"])
    reopen(repo)
    close(repo)
    assert after(repo) == (1, 0, [])


def test_a_closing_of_old_work_the_range_wrote_wrong_and_wrote_again_takes_no_work(repo):
    """In a pull request of its own: recorded on the wrong commit of the base, then taken out and closed on the right
    one."""
    old = landed(repo)
    close(repo, sha=head(repo, "main~1"), item="X1")
    put(repo, {"state/X1.toml": STATE.format(closing="")}, "chore: take it out")
    close(repo, sha=old, item="X1")
    assert after(repo) == (1, 0, [])


def test_a_closing_the_base_took_out_and_wrote_again_is_not_the_ranges(repo):
    """The branch of another item merges `main` with the closing out, and again with the new one."""
    close(repo)
    landed(repo)
    put(repo, {"src/b.py": "b = 9\n"}, "feat: another thing")
    on(repo, "main", {"state/N7.toml": STATE.format(closing="")}, "chore: reopen it")
    merge(repo)
    git(repo, "switch", "-q", "main")
    close(repo, sha=put(repo, {"src/a.py": "a = 9\n"}, "fix: a defect of it"))
    git(repo, "switch", "-q", "work")
    merge(repo)
    assert after(repo) == (0, 0, [])


def test_a_closing_that_names_a_commit_of_the_base_the_head_has_not_yet_is_not_lost(repo):
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    work = head(repo)
    close(repo, sha=head(repo, "main"))
    assert after(repo) == (1, 0, [f"{AFTER}{work[:7]} changes 'src/a.py'"])


def test_two_items_closed_in_one_range_are_judged_each(repo):
    put(repo, {"src/b.py": "b = 2\n", "state/N8.toml": "[done]\n"}, "feat: the other item's work")
    close(repo)
    close(repo, item="N8")
    assert after(repo) == (2, 0, [])
    sha = put(repo, {"src/b.py": "b = 3\n"}, "fix: one more thing")
    assert said(repo) == [f"{at}after the commit it names, {sha[:7]} changes 'src/b.py'"
                          for at in (AT, AT.replace("N7", "N8"))]


def test_an_item_that_takes_another_id_closes_on_the_commit_that_gives_it(repo):
    """Its state moves, and names the commit it named: what gives it the id came after. `close --again --commit` names
    that one, and takes the place of a closing the base had."""
    close(repo)
    landed(repo)
    git(repo, "mv", "state/N7.toml", "state/N9.toml")
    sha = put(repo, {"roadmap/a.toml": ROADMAP.replace("N7", "N9")}, "docs: give it another id")
    assert after(repo) == (1, 0, [f"{AFTER.replace('N7', 'N9')}{sha[:7]} changes 'roadmap/a.toml'"])
    close(repo, sha=sha, item="N9")
    assert after(repo) == (1, 0, [])


def test_a_project_records_what_it_closed_before_in_a_pull_request_of_its_own(repo):
    """As when it adopts the tool: the closings of old work name what the base has, and come with nothing else, after the
    roadmap they are of. Beside work, each is found."""
    old = landed(repo)
    states = {f"state/X{n}.toml": closed(old) for n in (1, 2, 3)}
    put(repo, states | {"pages/P.md": "three closed\n"}, "chore: record what was closed before")
    assert after(repo) == (3, 0, [])
    git(repo, "reset", "-q", "--hard", "main")
    sha = put(repo, states | {"roadmap/a.toml": ROADMAP + "# adopted\n"}, "feat: adopt the tool")
    assert after(repo) == (3, 0, [f"{AFTER.replace('N7', f'X{n}')}{sha[:7]} changes 'roadmap/a.toml'" for n in (1, 2, 3)])


def test_a_closing_on_the_commit_another_items_closing_names_is_found(repo):
    """It names what the base has, and lacks its own item's work."""
    named = head(repo)
    close(repo)
    landed(repo)
    sha = put(repo, {"src/b.py": "b = 2\n", "state/N8.toml": "[done]\n"}, "feat: the other item's work")
    close(repo, sha=named, item="N8")
    assert after(repo) == (1, 0, [f"{AFTER.replace('N7', 'N8')}{sha[:7]} changes 'src/b.py'"])


def test_a_closing_is_read_only_in_a_state_as_the_tool_reads_one(repo):
    text = closed(head(repo))
    put(repo, {"other/N7.toml": text, "state/sub/N7.toml": text, "state/.N7.toml": text, "state/N7.txt": text,
               "examples/shelf/state/B1.toml": text}, "docs: five files that are no state")
    put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    assert after(repo) == (0, 0, [])


def test_a_state_taken_out_of_the_tree_is_no_closing(repo):
    close(repo)
    git(repo, "rm", "-q", "state/N7.toml")
    git(repo, "commit", "-q", "-m", "chore: drop the state")
    assert after(repo) == (0, 0, [])


@pytest.mark.parametrize("text", ["closed = 1\n", "[closed]\ncommits = 1\n", "[closed]\ncommits = []\n"])
def test_a_closing_of_no_shape_is_read_as_none_and_breaks_nothing(repo, text):
    """`check` finds such a state; here it is one with no closing, at the head and where the head left the base."""
    on(repo, "main", {"state/N3.toml": text}, "chore: a state of no shape")
    merge(repo)
    close(repo)
    put(repo, {"state/N8.toml": text}, "chore: another state of no shape")
    assert after(repo) == (1, 0, [])


def test_a_state_that_did_not_read_before_the_head_is_one_with_no_closing(repo):
    put(repo, {"state/N7.toml": "[closed]\ncommits = [" + "9" * 5000 + "]\n"}, "chore: break the state")
    close(repo)
    assert after(repo) == (1, 0, [])
    close(repo, sha=head(repo, "HEAD~2"), mark="33333333")
    assert OVER in said(repo)[0]


def at(repo, when, files, message):
    """A commit dated as given, on the branch checked out: git picks among merge bases by their dates."""
    for rel, text in files.items():
        (repo / rel).parent.mkdir(parents=True, exist_ok=True)
        (repo / rel).write_text(text, encoding="utf-8", newline="\n")
    git(repo, "add", "-A")
    subprocess.run(["git", "-C", str(repo), "commit", "-q", "-m", message], check=True, capture_output=True,
                   env={**ENV, "GIT_AUTHOR_DATE": when, "GIT_COMMITTER_DATE": when})


@pytest.mark.parametrize(("early", "late"), [("main", "other"), ("other", "main")])
def test_a_closing_the_head_has_from_the_base_is_known_through_a_branch_the_base_merged_later(repo, early, late):
    """The head took a closing from `main`, and merged a branch that `main` merged later: two merge bases, one of
    which has that closing. `main` then wrote the closing again with its commit: the head's is the one `main` has."""
    dates = {early: "2026-01-01T00:00:00 +0000", late: "2026-01-02T00:00:00 +0000"}
    git(repo, "switch", "-q", "-c", "other", "main")
    at(repo, dates["other"], {"src/o.py": "o = 1\n"}, "feat: another branch")
    git(repo, "switch", "-q", "main")
    text = closed(head(repo, "main"))
    at(repo, dates["main"], {"state/N3.toml": text}, "chore: close another item")
    git(repo, "switch", "-q", "work")
    merge(repo)
    merge(repo, other="other")
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge pull request #2 from x/other", "other")
    put(repo, {"state/N3.toml": text.replace("11111111", "22222222")}, "chore: record the other item again")
    git(repo, "switch", "-q", "work")
    assert len(git(repo, "merge-base", "--all", "main", "work").split()) == 2
    assert after(repo) == (0, 0, [])


def test_a_closing_taken_from_a_branch_the_base_merged_later_and_wrote_again_is_the_bases(repo):
    """The head merged another branch, which had closed its item. `main` merged that branch later, and wrote its
    closing again with the commit it named: the head, not yet up to date, holds a closing `main` has."""
    git(repo, "switch", "-q", "-c", "other", "main")
    work = put(repo, {"src/o.py": "o = 1\n"}, "feat: another item's work")
    text = closed(work)
    put(repo, {"state/N3.toml": text}, "chore: close the other item")
    git(repo, "switch", "-q", "work")
    merge(repo, other="other")
    close(repo)
    git(repo, "switch", "-q", "main")
    git(repo, "merge", "-q", "--no-ff", "-m", "Merge pull request #2 from x/other", "other")
    put(repo, {"state/N3.toml": text.replace("11111111", "22222222")}, "chore: record the other item again")
    git(repo, "switch", "-q", "work")
    assert after(repo) == (1, 0, [])


@pytest.mark.parametrize("how", ["another repository's commit", "the whole hash"])
def test_a_closing_the_base_had_that_keeps_the_roots_commit_is_not_the_ranges(repo, how):
    """Corrected beside other work, as when its card gives a proof in another repository and `close --again` names a commit
    of each: the root's attests what it attested. There is no pull request apart for it: `check` asks for both at once."""
    named = head(repo)
    close(repo, sha=named[:7])
    landed(repo)
    declare(repo, {"repo": ".", "lib": "../lib"})
    put(repo, {"cards/N7.toml": "x = 1\n", "src/b.py": "b = 5\n"}, "docs: a proof in another repository")
    text = closed(named[:7])
    put(repo, {"state/N7.toml": text.replace(named[:7], named) if how == "the whole hash" else
               text.replace('"]\n', '", "lib@1111111"]\n')}, "chore: record it again")
    assert after(repo) == (0, 0, [])


def test_a_closing_whose_commit_the_head_lost_is_found(repo):
    lost = head(repo)
    git(repo, "commit", "-q", "--amend", "-m", "feat: work, said again")
    close(repo, sha=lost)
    assert after(repo) == (1, 0, [f"{AT}names '{lost}', {LOST}"])


def test_a_closing_left_behind_by_a_rebase_is_found(repo):
    lost = head(repo)
    close(repo)
    on(repo, "main", {"src/b.py": "b = 2\n"}, "feat: main moves")
    git(repo, "rebase", "-q", "main")
    assert said(repo) == [f"{AT}names '{lost}', {LOST}"]


@pytest.mark.parametrize("given", ['"repo@HEAD"', '"repo@--all"', '"repo@0123abc\\n::error::said"', '"repo@ABCDEF0"',
                                   '"repo@abc"', '"repo@"', '"repo"', '"repo@{five}"', '"repo@{upper}"'])
def test_a_commit_named_in_no_form_of_a_hash_is_one_the_head_does_not_hold(repo, given):
    """The last two are the branch's own last commit, by too few digits and in capitals: git would take both."""
    given = given.format(five=head(repo)[:5], upper=head(repo).upper())
    put(repo, {"state/N7.toml": closed("x").replace('"repo@x"', given)}, "chore: close it")
    lines = said(repo)
    assert len(lines) == 1 and lines[0].endswith(LOST) and "\n" not in lines[0] and lines[0].isascii(), lines


def test_each_commit_a_closing_names_is_held_by_the_head(repo):
    text = closed(head(repo)).replace('"]\n', '", "repo@' + "0" * 40 + '"]\n')
    put(repo, {"state/N7.toml": text}, "chore: close it")
    assert said(repo) == [f"{AT}names '{'0' * 40}', {LOST}"]


def two(first, second):
    """A state whose closing names two commits."""
    return closed(first).replace('"]\n', f'", "repo@{second}"]\n')


def test_each_commit_a_closing_names_holds_what_came_before_it(repo):
    first, second = head(repo), put(repo, {"src/b.py": "b = 2\n"}, "feat: more work")
    put(repo, {"state/N7.toml": two(first, second)}, "chore: close it")
    assert after(repo) == (1, 0, [])


def test_a_closing_that_names_a_commit_of_its_own_beside_one_of_the_base_is_the_ranges(repo):
    close(repo)
    on(repo, "main", {"src/a.py": "a = 3\n"}, "feat: main moves")
    sha = merge(repo, resolved={"src/a.py": "a = 2 + 3\n"})
    put(repo, {"state/N7.toml": two(head(repo, "main"), sha)}, "chore: close it")
    lines = said(repo)
    assert len(lines) == 1 and OVER in lines[0], lines


def test_a_tag_named_as_a_short_hash_is_not_the_commit(repo):
    short = head(repo)[:7]
    close(repo, sha=short)
    work = put(repo, {"src/a.py": "a = 4\n"}, "fix: one more thing")
    git(repo, "tag", short, work)
    assert said(repo) == [f"{AFTER}{work[:7]} changes 'src/a.py'"]


def test_a_short_hash_that_begins_more_than_one_commit_names_none(repo, monkeypatch):
    short = head(repo)[:7]
    close(repo, sha=short)
    answering(monkeypatch, "--batch-check", f"{short}^{{commit}} ambiguous\n")
    assert said(repo) == [f"{AT}names '{short}', {LOST}"]


def test_a_short_hash_a_commit_shares_with_a_file_names_the_commit(repo):
    """Seven digits that begin a commit and a file: found by trying files, as many as it takes for four digits, which
    git is asked for here as it is for seven."""
    sha = head(repo)
    text = next(str(n) for n in itertools.count() if hashlib.sha1(b"blob %d\0%d" % (len(str(n)), n)).hexdigest()[:4] == sha[:4])
    assert blob(repo, text)[:4] == sha[:4]
    done = subprocess.run(["git", "-C", str(repo), "cat-file", "--batch-check"], input=f"{sha[:4]}^{{commit}}\n".encode(),
                          env=ENV, capture_output=True, check=True)
    assert done.stdout.decode().split()[:2] == [sha, "commit"]
