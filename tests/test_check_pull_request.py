"""The check of a pull request's commits and title, against a repository of planted commits: each refusal, each merge
subject git and GitHub write, both modes and failing closed; the history of `main`; the workflow that runs it; and the
rules for contributors it holds, as `AGENTS.md` and the contributing guide say them."""
import importlib.util
import re
import shutil
import subprocess

import pytest
from doors import LANGS, ROOT, found, read
from pr_repo import TOOL, Planted, check, git

# What a refusal says: the commit's name, what is wrong in words of these, and the right form with an example.
REFUSED = [
    (b"Update README.md", "subject"), (b"feat(cli): read a range", "subject"), (b"Feat: read a range", "subject"),
    (b"fixup! feat: read a range", "subject"), (b"perf: read faster", "subject"),
    (b'Revert "feat: read a range"', "subject"), (b"feat:read a range", "subject"),
    (b"feat: read a range\n\nWhy it reads one.", "body"),
    (b"feat: read a range\n\nCo-Authored-By: A helper <helper@example.com>", "body"),
    (b"feat: read a range\nwith a second line", "body"),
    (b"feat: close N7", "names an item"), (b"feat: speak of n7", "names an item"),
    (b"feat: the N7-2 case", "names an item"), (b"docs: say what P1 was", "names an item"),
    (b"fix: the case (n7)", "names an item"),
]
TAKEN = [b"feat: read a range", b"fix: speak UTF-8 only", b"docs: P70 is no item", b"test: plant a merge",
         b"chore: close the route", b"ci: run the check", b"refactor: split the reader",
         b"docs: P10 is no item", b"docs: XN7 is no item"]
# Each subject git writes for a merge, the forms of a merge of many included, and GitHub's; the body of a merge passes.
MERGES = [
    b"Merge branch 'a'", b"Merge branch 'a' of https://example.com/repo", b"Merge branch 'a' into feature",
    b"Merge branches 'a' and 'b'", b"Merge branches 'a', 'b' and 'c'", b"Merge branches 'a', 'b', and 'c'",
    b"Merge remote-tracking branch 'origin/main'", b"Merge remote-tracking branches 'origin/a' and 'origin/b'",
    b"Merge commit '0123abc'", b"Merge commit ':/d'", b"Merge commits '0123abc' and '4567def'", b"Merge tag 'v1'",
    b"Merge tags 'v1' and 'v2'", b"Merge https://example.com/repo", b"Merge branches 'a' and 'c', tag 'lw'",
    b"Merge branch 'a', tag 'v1'; commit '0123abc'", b"Merge pull request #12 from someone/a-branch\n\ndocs: a title",
    b"Merge branch 'main'\n\n# Conflicts:\n#\tAGENTS.md", b"Merge branch 'N7'", b"Merge feat/N7",
    b"Merge branch 'a'\n\nCo-Authored-By: A helper <helper@example.com>\nSee N7.",
]
# A merge's subject of free words, which git never writes; a path with no `/` is refused, though `git pull sub` writes it.
FREE = [b"Merge N7", b"Merge WIP", b"Merge branch 'a' and my own words", b"Merge tag 'a b c'", b"Merge N7:",
        b"Merge sub", b"Merge host:repo", b"Merge branch 'main' of origin and fix the conflicts"]
# How `git merge` and `git pull` hand a merge on to `git fmt-merge-msg`, whose subject passes; and a pull from a path
# with a space, which free words cannot be told from, refused as `AGENTS.md` says.
WRITTEN = ["branch 'it's' of .", "remote-tracking branch 'origin/o'k' of .", "tag 'v1'' of .",
           "branch 'side' (early part) of .", "branch 'side' (early part) of .\n{side}\t\tbranch 'other' of ."]
SPACED = ["branch 'main' of /tmp/my repo", "/tmp/my repo"]


@pytest.fixture(scope="module")
def planted(tmp_path_factory):
    return Planted(tmp_path_factory.mktemp("pr") / "repo")


def refused(planted, sha, what):
    code, out = check(planted.root, "--range", f"{planted.base}..{sha}")
    assert code == 1, out
    assert sha[:7] in out and what in out and "for example" in out


@pytest.mark.parametrize("message, what", REFUSED)
def test_a_commit_out_of_the_rule_is_refused(planted, message, what):
    refused(planted, planted.commit(message), what)


@pytest.mark.parametrize("message", TAKEN)
def test_a_commit_of_the_rule_passes(planted, message):
    code, out = check(planted.root, "--range", f"{planted.base}..{planted.commit(message)}")
    assert (code, "checked 1 commit(s)" in out) == (0, True), out


@pytest.mark.parametrize("message", MERGES)
def test_each_merge_subject_git_and_github_write_passes(planted, message):
    code, out = check(planted.root, "--range", f"{planted.base}..{planted.merge(message)}")
    assert (code, "checked 2 commit(s)" in out) == (0, True), out


@pytest.mark.parametrize("message", FREE)
def test_a_merge_of_free_words_is_refused(planted, message):
    refused(planted, planted.merge(message), "merge subject")


@pytest.mark.parametrize("line, code", [*((line, 0) for line in WRITTEN), *((line, 1) for line in SPACED)])
def test_a_merge_git_writes_passes_save_a_pull_from_a_path_with_a_space(tmp_path, line, code):
    repo = Planted(tmp_path / "git")
    subject, sha = repo.written(line)
    got, out = check(repo.root, "--range", f"{repo.base}..{sha}")
    assert subject.startswith("Merge ") and got == code, (subject, out)


@pytest.mark.parametrize("merge", [False, True])
def test_a_commit_with_no_signature_is_refused(planted, merge):
    # A commit with no `gpgsig` header, a merge too: whether a signature verifies is the ruleset's.
    side = planted.commit(b"feat: work on a side branch")
    parents = (planted.base, side) if merge else (planted.base,)
    message = b"Merge branch 'a'" if merge else b"feat: read a range"
    refused(planted, planted.commit(message, parents=parents, signed=False), "signature")


@pytest.mark.parametrize("encoding", [b"ISO-8859-1", None])
def test_a_message_that_is_not_utf8_is_refused(planted, encoding):
    refused(planted, planted.commit(b"feat: read caf\xe9", encoding=encoding), "UTF-8")


@pytest.mark.parametrize("merge, message, example", [(False, b"Merge branch 'side'", "`feat: "),
                                                     (True, b"chore: merge main", "`Merge branch 'main'`")])
def test_a_refusal_gives_an_example_of_its_kind(planted, merge, message, example):
    # One parent under a merge's subject, as `git cherry-pick -m 1` leaves it, and a merge under a typed subject.
    sha = planted.merge(message) if merge else planted.commit(message)
    code, out = check(planted.root, "--range", f"{planted.base}..{sha}")
    assert code == 1 and out.count("for example") == 1 and f"for example {example}" in out, out


@pytest.mark.parametrize("title, code", [("feat: check a pull request", 0), ("Update CONTRIBUTING.md", 1),
                                         ("feat: close N7", 1), ("", 1)])
def test_a_title_keeps_the_rule_of_a_subject(planted, title, code):
    got, out = check(planted.root, "--range", f"{planted.base}..{planted.commit(b'feat: read a range')}",
                     "--title", title)
    assert got == code and ("title" in out) == bool(code), out


def test_a_range_with_no_commit_passes_and_says_so(planted):
    code, out = check(planted.root, "--range", f"{planted.base}..{planted.base}")
    assert code == 0 and "no commit in the range" in out


def test_a_range_that_does_not_resolve_fails_closed(planted):
    code, out = check(planted.root, "--range", "nowhere..also-nowhere")
    assert code == 2 and "range" in out


def test_a_range_git_would_read_as_an_option_fails_closed(planted, tmp_path):
    kept = tmp_path / "kept.txt"
    kept.write_text("kept\n", encoding="utf-8")
    for spec in ("--branches=nowhere", f"--output={kept}"):
        code, out = check(planted.root, f"--range={spec}")
        assert code == 2 and "range" in out and kept.read_text(encoding="utf-8") == "kept\n", out


def test_one_rev_is_checked_down_to_the_root(planted):
    sha = planted.commit(b"feat: read a range")
    code, out = check(planted.root, "--range", sha)
    assert code == 0 and "checked 2 commit(s)" in out and planted.base in out


def test_the_roadmap_is_read_at_the_top_of_the_repository(planted):
    # From a folder below the top, or from one with a roadmap of its own, the ids are still the repository's.
    sha = planted.commit(b"feat: close N7")
    other = planted.root / "examples" / "x" / "roadmap"
    other.mkdir(parents=True, exist_ok=True)
    (other / "a.toml").write_text('[[item]]\nid = "Q1"\ntitle = "Another thing"\n', encoding="utf-8")
    for where in (planted.root / "examples", other.parent):
        code, out = check(where, "--range", f"{planted.base}..{sha}")
        assert code == 1 and "N7" in out, out


def test_a_repository_with_no_roadmap_fails_closed(tmp_path):
    bare = Planted(tmp_path / "bare")
    sha = bare.commit(b"feat: close N7")
    shutil.rmtree(bare.root / "roadmap")
    code, out = check(bare.root, "--range", f"{bare.base}..{sha}")
    assert code == 2 and "roadmap" in out, out


def test_an_event_with_no_pull_request_has_nothing_to_check(planted):
    code, out = check(planted.root, "--event", planted.event({"ref": "refs/heads/main"}))
    assert code == 0 and "nothing to check" in out


def test_a_pull_request_is_checked_from_its_test_merge(planted):
    head = planted.commit(b"feat: read a range")
    planted.at(planted.commit(b"Merge test", parents=(planted.base, head)))
    code, out = check(planted.root, "--event", planted.pull_request(head))
    assert code == 0 and "checked 1 commit(s)" in out, out
    code, out = check(planted.root, "--event", planted.pull_request(head, title="Update README.md"))
    assert code == 1 and "title" in out, out


def test_a_refused_commit_of_a_pull_request_is_named(planted):
    head = planted.commit(b"Update README.md")
    planted.at(planted.commit(b"Merge test", parents=(planted.base, head)))
    code, out = check(planted.root, "--event", planted.pull_request(head))
    assert code == 1 and head[:7] in out, out


def test_a_closed_pull_request_has_nothing_to_check(planted):
    head = planted.commit(b"Update README.md")
    code, out = check(planted.root, "--event", planted.pull_request(head, state="closed"))
    assert code == 0 and "closed" in out


@pytest.mark.parametrize("event, says", [("not an event", "event"), ({"pull_request": {"title": "feat: a"}}, "event"),
                                         ([], "event")])
def test_an_event_not_read_fails_closed(planted, event, says):
    code, out = check(planted.root, "--event", planted.event(event))
    assert code == 2 and says in out


# A pull request of a shape GitHub does not write: what is missing or of another type, the check could not check.
SHAPES = ["x", {"head": "x", "title": "feat: a"}, {"head": {"sha": 1}, "title": "feat: a"}, {"title": None}, {},
          {"title": 5}]


@pytest.mark.parametrize("pull", SHAPES)
def test_a_pull_request_of_another_shape_fails_closed(planted, pull):
    head = planted.commit(b"feat: read a range")
    planted.at(planted.commit(b"Merge test", parents=(planted.base, head)))
    pull = {"head": {"sha": head}, **pull} if isinstance(pull, dict) and "head" not in pull else pull
    code, out = check(planted.root, "--event", planted.event({"pull_request": pull}))
    assert code == 2 and "not checked" in out and "Traceback" not in out, out


def test_a_head_that_is_no_merge_fails_closed(planted):
    head = planted.commit(b"feat: read a range")
    planted.at(head)
    code, out = check(planted.root, "--event", planted.pull_request(head))
    assert code == 2 and "two parents" in out


def test_a_test_merge_of_another_head_fails_closed(planted):
    head, other = planted.commit(b"feat: read a range"), planted.commit(b"feat: read another range")
    planted.at(planted.commit(b"Merge test", parents=(planted.base, other)))
    code, out = check(planted.root, "--event", planted.pull_request(head))
    assert code == 2 and "head of the pull request" in out


def test_a_pull_request_with_no_commit_fails_closed(planted):
    planted.at(planted.commit(b"Merge test", parents=(planted.base, planted.base)))
    code, out = check(planted.root, "--event", planted.pull_request(planted.base))
    assert code == 2 and "no commit" in out


def test_a_shallow_clone_fails_closed(tmp_path):
    shallow = Planted(tmp_path / "shallow")
    head = shallow.commit(b"feat: read a range")
    shallow.at(shallow.commit(b"Merge test", parents=(shallow.base, head)))
    (shallow.root / ".git" / "shallow").write_text(shallow.base + "\n", encoding="utf-8")
    assert git(shallow.root, "rev-parse", "--is-shallow-repository") == "true"
    code, out = check(shallow.root, "--event", shallow.pull_request(head))
    assert code == 2 and "shallow" in out


@pytest.mark.parametrize("spec", ["{base}..{head}", "{base}...{head}", "{head}"])
def test_a_range_on_a_shallow_clone_fails_closed(tmp_path, spec):
    # Past the edge, a commit that breaks the rule cannot be read: no range may pass without it.
    shallow = Planted(tmp_path / "shallow")
    edge = shallow.commit(b"feat: cut here", parents=(shallow.commit(b"Update README.md"),))
    head = shallow.commit(b"feat: read a range", parents=(edge,))
    (shallow.root / ".git" / "shallow").write_text(edge + "\n", encoding="utf-8")
    code, out = check(shallow.root, "--range", spec.format(base=shallow.base, head=head))
    assert code == 2 and "shallow" in out, out


MERGED = "f0e0c320bf15811beaa070a8b5477d320bcf69d1"


def test_the_history_of_main_keeps_the_rule():
    # The merge that brought in the documentation's translations, its whole history down to the root: no false refusal.
    # A clone with no such history, as a shallow checkout, cannot run it.
    shallow = git(ROOT, "rev-parse", "--is-shallow-repository") == "true"
    known = subprocess.run(["git", "-C", str(ROOT), "cat-file", "-e", MERGED], capture_output=True).returncode == 0
    if shallow or not known:
        pytest.skip("this clone does not hold the history of main")
    root = git(ROOT, "rev-list", "--max-parents=0", MERGED)
    code, out = check(ROOT, "--range", MERGED)
    assert code == 0 and "checked 248 commit(s)" in out and root in out, out


WORKFLOW = ".github/workflows/commits.yml"
STEP = ("      - name: Each commit of a pull request, and its title, keep the rule on commits\n"
        '        run: python tools/check_pull_request.py --event "$GITHUB_EVENT_PATH"\n')


def test_the_check_runs_in_a_workflow_of_its_own():
    workflow = read(WORKFLOW)
    assert re.search(r"(?m)^  commits:$", workflow) and STEP in workflow
    assert "types: [opened, synchronize, reopened, edited]" in workflow
    assert "fetch-depth: 0" in workflow and "persist-credentials: false" in workflow
    assert "permissions:\n  contents: read\n" in workflow
    assert not re.search(r"(?m)^\s*(?:-\s*)?(?:if|continue-on-error)\s*:", workflow)
    assert "github.event.pull_request.title" not in workflow


def test_the_tests_run_on_a_full_clone():
    assert "      - uses: actions/checkout@v4\n        with:\n          fetch-depth: 0\n" in read(".github/workflows/ci.yml")


def test_agents_lists_the_types_the_check_takes():
    spec = importlib.util.spec_from_file_location("check_pull_request", TOOL)
    tool = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(tool)
    rule = found(r"with a type of (.+?) and no scope", read("AGENTS.md").replace("\n  ", " "), "AGENTS.md lists no types")
    assert re.findall(r"`(\w+)`", rule) == list(tool.TYPES)


PARTS = ["### Every change", "### A change made inside the project", "### A pull request from outside"]


def parts(text):
    """The `###` headings of a text's rules for contributors, up to the next `##`."""
    section = text.partition("## For contributors (people or agents)\n")[2]
    return re.findall(r"(?m)^### .+$", re.split(r"(?m)^## ", section, maxsplit=1)[0])


def test_agents_splits_the_rules_for_contributors_in_three():
    assert parts(read("AGENTS.md")) == PARTS


def contributors(headings):
    """A text whose rules for contributors hold these parts, and a section after them with a part of its own."""
    return "## For contributors (people or agents)\n\n" + "\n\n".join(headings) + "\n\n## Next\n\n### Not a part\n"


@pytest.mark.parametrize("headings", [[*PARTS, "### One more"], [*PARTS, PARTS[0]], [PARTS[1], PARTS[0], PARTS[2]],
                                      PARTS[:2]])
def test_a_part_more_less_or_out_of_order_is_found(headings):
    assert parts(contributors(PARTS)) == PARTS and parts(contributors(headings)) != PARTS


def rules_unlinked(text):
    """The parts of `AGENTS.md` with the rules for a pull request that a guide does not link."""
    return [anchor for anchor in ("every-change", "a-pull-request-from-outside")
            if not re.search(rf"\]\((?:\.\./\.\./)?AGENTS\.md#{anchor}\)", text)]


@pytest.mark.parametrize("name", ["CONTRIBUTING.md", *(f"docs/{lang}/CONTRIBUTING.md" for lang in LANGS)])
def test_the_guide_links_the_rules_for_a_pull_request(name):
    assert rules_unlinked(read(name)) == []


def test_a_guide_that_misses_a_part_of_the_rules_is_found():
    text = "[a](AGENTS.md#every-change) [b](../../AGENTS.md#a-pull-request-from-outside)\n"
    assert rules_unlinked(text) == []
    assert rules_unlinked(text.replace("#every-change", "#principles")) == ["every-change"]
    assert rules_unlinked(text.replace("#a-pull-request-from-outside", "#principles")) == ["a-pull-request-from-outside"]
