"""The findings as they are said: each kind `check` gives, and each reason `close` refuses a commit for, with its exact
line, so that what carries a finding to the edge can change without changing a letter of what a person reads."""
import re

import pytest
from conftest import ask, git, prove
from planted import CASES

from aidd_notch import page_check, repos
from aidd_notch.pages import V


def findings(out):
    """The lines `check` gives under its count of findings, without their dash."""
    lines = out.splitlines()
    start = next(n for n, line in enumerate(lines) if line.endswith("finding(s):")) + 1
    return [line[2:] for line in lines[start:]]


@pytest.mark.parametrize("change, rendered, lines", [case[1:] for case in CASES], ids=[case[0] for case in CASES])
def test_each_finding_has_its_lines(project, capsys, change, rendered, lines):
    change(project)
    if rendered:
        assert ask(project, capsys, "render")[0] == 0
    code, out = ask(project, capsys, "check")
    said = findings(out)
    assert code == 1 and len(said) == len(lines), out
    for line, expected in zip(said, lines):
        assert line.startswith(expected[:-1]) if expected.endswith("…") else line == expected, out


ONE = ["# Title\n\n- ", V("alpha", "x: a"), "\n"]
NONE = ["# Title\n\nSome text of the generator.\n"]
UNREACHED = [
    ("a token drawn away", lambda html, n: re.sub(r"VALUEQ*\d+ZZ", "", html, count=1), ONE,
     "p.md: the page's skeleton does not show each value once"),
    ("text past the page's end", lambda html, n: html + "<p>more</p>\n" if n == 2 else html, NONE,
     "p.md: the page holds more than the skeleton and the values"),
    ("a page that differs at its start", lambda html, n: "<p>x</p>\n" + html if n == 2 else html, NONE,
     "p.md: the generator's text: on the page the value does not appear as written: it changes what stands around it"),
]


@pytest.mark.parametrize("fake, parts, line", [case[1:] for case in UNREACHED], ids=[case[0] for case in UNREACHED])
def test_the_findings_no_data_reaches_have_their_lines(monkeypatch, fake, parts, line):
    """No data reaches these: the renderer is replaced by one that draws the page otherwise."""
    real, calls = page_check.draw, []

    def draw(text):
        calls.append(text)
        return fake(real(text), len(calls))

    monkeypatch.setattr(page_check, "draw", draw)
    assert page_check.check_page("p.md", parts) == [line]


def ready(project, capsys):
    """B2 with every step ticked, its proofs written first, in a git repository of its own; the commit's hash."""
    prove(project, "B2", 3, 4)
    for n in ("3", "4"):
        assert ask(project, capsys, "step", "B2", n, "--by", "agent")[0] == 0, n
    git(project, "init", "-q", "-b", "main")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "start")
    return git(project, "rev-parse", "HEAD").strip()


def refused(project, capsys, commit):
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--commit", commit)
    assert code == 2 and out.startswith("the closing of B2 is not written:\n"), out
    return out.splitlines()[1:]


def test_each_refusal_of_a_commit_has_its_line(project, capsys, tmp_path):
    head = ready(project, capsys)
    tree = git(project, "rev-parse", "HEAD^{tree}").strip()
    assert refused(project, capsys, f"elsewhere@{head}") == [f"- elsewhere@{head}: not this card's repository (shelf)"]
    assert refused(project, capsys, f"shelf@{tree}") == [f"- shelf@{tree}: is a tree, not a commit"]
    assert refused(project, capsys, "shelf@" + "0" * 40) == ["- shelf@" + "0" * 40 + ": no such commit in the root's git"]
    clone = tmp_path / "clone"
    (project / "notes.txt").write_text("a second commit\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "second")
    git(tmp_path, "clone", "-q", "--depth", "1", f"file://{project}", str(clone))
    assert refused(clone, capsys, f"shelf@{head}") == [
        f"- shelf@{head}: its repository cannot be reached: this clone of it is shallow, and the commit may be older"]
    (project / ".git").rename(tmp_path / "git")
    assert refused(project, capsys, f"shelf@{head}") == [
        f"- shelf@{head}: its repository cannot be reached: git cannot be asked from {project}"]
    (project / "cards" / "B2.toml").write_text((project / "cards" / "B2.toml").read_text(encoding="utf-8").replace(
        'repos = ["shelf"]', 'repos = ["shelf", "other"]'), encoding="utf-8", newline="\n")
    assert refused(project, capsys, f"shelf@{head}") == [
        f"- shelf@{head}: its repository cannot be reached: a card of more than one repository is closed by hand until "
        "the project says where each one is"]
    assert repos.judged(project, "shelf@abc", "abc ambiguous") == "shelf@abc: more than one object begins so: give more digits"
