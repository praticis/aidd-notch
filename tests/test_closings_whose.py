"""Whose a closing is: the range's own, when a commit of it wrote the closing, or took it out before it came back; or the
base's, which the range may correct, move or bring by a merge and never answers for."""
import pytest
from closings_repo import (AFTER, AT, MOVES, STATE, after, begun, close, closed, codes, head, landed, merge,  # noqa: F401
                           on, put, reopen, repo, said)
from conftest import git
from pr_repo import ROADMAP
from two import declare

OVER = AT + "was written over another closing that the range wrote"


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


@pytest.mark.parametrize("first", ["a side merged", "a short hash"])
def test_a_closing_the_range_wrote_over_is_found_whatever_it_came_by(repo, first):
    if first == "a short hash":
        close(repo, sha=head(repo)[:7])
    else:
        git(repo, "switch", "-q", "-c", "side")
        close(repo)
        git(repo, "switch", "-q", "work")
        put(repo, {"src/b.py": "b = 5\n"}, "feat: beside it")
        merge(repo, other="side")
    close(repo, sha=put(repo, MOVES, "fix: one more thing"))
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


def test_a_closing_of_the_base_that_a_merge_brought_and_both_corrected_is_not_the_ranges(repo):
    on(repo, "main", {"state/N3.toml": closed(head(repo, "main"))}, "chore: close another item")
    merge(repo)
    moved = on(repo, "main", {"src/m.py": "m = 1\n"}, "refactor: move the proof")
    on(repo, "main", {"state/N3.toml": closed(moved)}, "chore: close it again")
    close(repo, sha=put(repo, {"src/n.py": "n = 1\n"}, "refactor: move the proof here"), item="N3")
    assert after(repo) == (1, 0, [])


@pytest.mark.parametrize("own", ["the project's", "another repository's alone"])
def test_a_closing_of_the_base_is_not_the_ranges_for_one_of_its_own_taken_out(repo, own):
    """The branch closed the item and took that out; then the base closed it, by itself, and git merged both alone."""
    theirs = head(repo)
    git(repo, "branch", "-f", "main")
    put(repo, {"src/c.py": "c = 1\n"}, "feat: more work")
    declare(repo, {"repo": ".", "lib": "../lib"})
    put(repo, {}, "chore: two repositories")
    close(repo, *(() if "project" in own else ("2222222",)), repo="repo" if "project" in own else "lib")
    put(repo, {"state/N7.toml": STATE.format(closing=""), "pages/P.md": "open\n"}, "chore: reopen it")
    on(repo, "main", {"state/N7.toml": closed(theirs)}, "chore: close it")
    merge(repo)
    assert after(repo) == (0, 0, [])


def test_a_closing_the_base_took_out_itself_is_not_the_ranges_for_one_of_its_own_taken_out(repo):
    """The branch has the base's old closing before its own; the base took it out, and closed the item by itself."""
    close(repo)
    landed(repo)
    put(repo, {"state/N8.toml": STATE.format(closing="")}, "chore: tick another item")
    on(repo, "main", {"state/N7.toml": STATE.format(closing="")}, "chore: reopen it")
    merge(repo)
    close(repo, sha=put(repo, {"src/c.py": "c = 1\n"}, "feat: another item's work"))
    reopen(repo)
    on(repo, "main", {"state/N7.toml": closed(on(repo, "main", {"src/b.py": "b = 9\n"}, "fix: it"))}, "chore: close it")
    merge(repo)
    assert after(repo) == (0, 0, [])


@pytest.mark.parametrize("first", ["the project's", "another repository's alone"])
def test_a_closing_the_range_took_out_is_the_ranges_though_the_base_corrected_it(repo, first):
    """The fix after it is in neither the base's old closing nor its new one."""
    declare(repo, {"repo": ".", "lib": "../lib"})
    put(repo, {}, "chore: two repositories")
    put(repo, {"state/N7.toml": closed(head(repo)) if "project" in first else closed("2222222", repo="lib")}, "chore: close it")
    landed(repo)
    reopen(repo)
    fix = put(repo, {"src/a.py": "a = 4\n"}, "fix: a defect of it")
    moved = on(repo, "main", {"src/moved.py": "a = 2\n"}, "refactor: move the proof")
    on(repo, "main", {"state/N7.toml": closed(moved)}, "chore: close it again")
    merge(repo, resolved={"state/N7.toml": closed(moved)})
    told, _, lines = after(repo)
    assert told == 1 and f"{AFTER}{fix[:7]} changes 'src/a.py'" in lines


def test_a_closing_a_merge_took_out_of_both_its_sides_is_the_ranges(repo):
    """Each side had closed the item by itself, and the merge left it open for a fix."""
    close(repo)
    on(repo, "main", {"state/N7.toml": closed(on(repo, "main", {"src/b.py": "b = 9\n"}, "feat: it"))}, "chore: close it")
    merge(repo, resolved={"state/N7.toml": STATE.format(closing="")})
    fix = put(repo, {"src/a.py": "a = 4\n"}, "fix: a defect of it")
    moved = on(repo, "main", {"src/moved.py": "a = 2\n"}, "refactor: move the proof")
    on(repo, "main", {"state/N7.toml": closed(moved)}, "chore: close it again")
    merge(repo, resolved={"state/N7.toml": closed(moved)})
    assert f"{AFTER}{fix[:7]} changes 'src/a.py'" in said(repo)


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


@pytest.mark.parametrize("by", ["a merge of the base, which corrected it", "hand, as the base has it"])
def test_a_closing_taken_out_after_the_range_corrected_it_is_the_ranges(repo, by):
    close(repo)
    landed(repo)
    theirs = (repo / "state/N7.toml").read_text(encoding="utf-8")
    close(repo, sha=put(repo, {"src/w.py": "a = 2\n"}, "refactor: move the proof here"))
    reopen(repo)
    fix = put(repo, {"src/a.py": "a = 4\n"}, "fix: a defect of it")
    moved = on(repo, "main", {"src/moved.py": "a = 2\n"}, "refactor: move the proof")
    if "corrected" in by:
        theirs = closed(moved)
        on(repo, "main", {"state/N7.toml": theirs}, "chore: close it again")
        merge(repo, resolved={"state/N7.toml": theirs})
    else:
        git(repo, "merge", "-q", "--no-ff", "--no-commit", "main")
        put(repo, {"state/N7.toml": theirs}, "Merge branch 'main' into work")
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


def test_items_whose_ids_pass_along_in_one_commit_close_on_it(repo):
    close(repo)
    put(repo, {"src/c.py": "c = 1\n"}, "feat: another item's work")
    close(repo, item="N8")
    landed(repo)
    git(repo, "mv", "state/N8.toml", "state/N9.toml")
    git(repo, "mv", "state/N7.toml", "state/N8.toml")
    named = put(repo, {}, "docs: give the items other ids")
    close(repo, sha=named, item="N9")
    close(repo, sha=named, item="N8")
    assert after(repo) == (2, 0, [])


@pytest.mark.parametrize("meanwhile", ["nothing", "the card is recorded again", "the base closes another item"])
def test_the_items_of_a_project_whose_folder_moves_close_on_the_commit_that_moves_it(tmp_path, meanwhile):
    """Or on the merge that brings there what the base closed meanwhile, where the project was."""
    top, items = begun(tmp_path / "repo", at="plan/"), ["N7"]
    # Text enough for git to tell where the state went.
    put(top, {"plan/state/N7.toml": closed(head(top)), "plan/state/N8.toml": STATE.format(closing="") + "# open\n" * 9},
        "chore: close it")
    landed(top)
    first = (top / "plan/state/N7.toml").read_text(encoding="utf-8")
    git(top, "mv", "plan", "roadmaps")
    again = {"roadmaps/state/N7.toml": first.replace("11111111", "22222222")} if "recorded" in meanwhile else {}
    named = put(top, again, "chore: move the project")
    assert len(said(top / "roadmaps")) == 1
    if "another item" in meanwhile:
        on(top, "main", {"plan/state/N8.toml": closed(head(top, "main")) + "# open\n" * 9}, "chore: close another item")
        named, items = merge(top), ["N7", "N8"]
    put(top, {f"roadmaps/state/{item}.toml": closed(named) for item in items}, "chore: close them again")
    assert after(top / "roadmaps") == (len(items), 0, [])
    put(top, {"roadmaps/state/N7.toml": closed(put(top, MOVES, "fix: one more thing"))}, "chore: and once more")
    assert codes(top / "roadmaps").count("closing-written-over") == 1


def test_a_closing_the_range_wrote_is_its_own_after_the_projects_folder_moves_too(tmp_path):
    top = begun(tmp_path / "repo", at="plan/")
    put(top, {"plan/state/N7.toml": closed(head(top))}, "chore: close it")
    git(top, "mv", "plan", "roadmaps")
    put(top, {"roadmaps/state/N7.toml": closed(put(top, {}, "chore: move the project"))}, "chore: close it again")
    assert after(top / "roadmaps") == (1, 0, [OVER])
