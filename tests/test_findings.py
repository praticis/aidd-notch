"""The findings as they are said: each kind `check` gives, and each reason `close` refuses a commit for, with its exact
line, so that what carries a finding to the edge can change without changing a letter of what a person reads."""
import ast
import datetime
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from codes import CODES, ELSEWHERE, KINDS
from conftest import ASCII, BOOM, EXAMPLE, as_json, ask, git, prove, said_in, script, swap, written
from planted import CASES, CAUSES, KEYS, MISTAKEN, NAMED, OTHERS, TABLES, UNREACHED, dumped
from test_example import MISTAKES

import aidd_notch
from aidd_notch import cli, model, ops, page_check, repos, store
from aidd_notch.findings import CATALOGUE, Finding, say
from aidd_notch.pages import V

# the closed keys of a finding's place
PLACES = {"family", "left", "item", "step", "read", "tick", "closed", "key", "entry", "source", "label", "table", "repo"}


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




@pytest.mark.parametrize("fake, parts, code, line", [case[1:] for case in UNREACHED], ids=[case[0] for case in UNREACHED])
def test_the_findings_no_data_reaches_have_their_lines(monkeypatch, fake, parts, code, line):
    """No data reaches these: the renderer is replaced by one that draws the page otherwise, whether or not the
    skeleton is drawn a second time."""
    real, calls = page_check.draw, []

    def draw(text):
        calls.append(text)
        return fake(real(text), len(calls))

    monkeypatch.setattr(page_check, "draw", draw)
    found = page_check.check_page("p.md", parts)
    assert [(f.code, say(f)) for f in found] == [(code, line)]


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
    """The lines of a closing refused for its commit, and the codes of its findings, which must say the same."""
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--commit", commit)
    assert code == 2 and out.startswith("the closing of B2 is not written:\n"), out
    with pytest.raises(ops.Refused) as refusal:
        ops.close(project, "B2", "author", None, [commit])
    found = refusal.value.found
    fielded(found)
    assert [f"- {say(f)}" for f in found] == out.splitlines()[1:]
    return [f.code for f in found] + out.splitlines()[1:]


def test_each_refusal_of_a_commit_has_its_line(project, capsys, tmp_path):
    head = ready(project, capsys)
    tree = git(project, "rev-parse", "HEAD^{tree}").strip()
    assert refused(project, capsys, f"elsewhere@{head}") == ["commit-elsewhere", f"- elsewhere@{head}: not this card's repository (shelf)"]
    assert refused(project, capsys, f"shelf@{tree}") == ["commit-not-commit", f"- shelf@{tree}: is a tree, not a commit"]
    assert refused(project, capsys, "shelf@" + "0" * 40) == ["commit-missing", "- shelf@" + "0" * 40 + ": no such commit in the root's git"]
    clone = tmp_path / "clone"
    (project / "notes.txt").write_text("a second commit\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "second")
    git(tmp_path, "clone", "-q", "--depth", "1", f"file://{project}", str(clone))
    assert refused(clone, capsys, f"shelf@{head}") == [
        "commit-shallow", f"- shelf@{head}: its repository cannot be reached: this clone of it is shallow, and the commit may be older"]
    (project / ".git").rename(tmp_path / "git")
    assert refused(project, capsys, f"shelf@{head}") == [
        "commit-no-git", f"- shelf@{head}: its repository cannot be reached: git cannot be asked from {project}"]
    (project / "cards" / "B2.toml").write_text((project / "cards" / "B2.toml").read_text(encoding="utf-8").replace(
        'repos = ["shelf"]', 'repos = ["shelf", "other"]'), encoding="utf-8", newline="\n")
    assert refused(project, capsys, f"shelf@{head}") == [
        "commit-many-repositories", f"- shelf@{head}: its repository cannot be reached: a card of more than one repository is closed by hand until "
        "the project says where each one is"]
    ambiguous = repos.judged(project, "shelf@abc", "abc ambiguous")
    assert (ambiguous.code, say(ambiguous)) == ("commit-ambiguous", "shelf@abc: more than one object begins so: give more digits")


def fielded(found):
    """The four fields of each finding: a code of the catalogue, a file or none, a place of closed keys whose values are
    texts, and parameters that are JSON."""
    for f in found:
        assert isinstance(f, Finding) and f.code in KINDS and (f.file is None or isinstance(f.file, str)), f
        assert set(f.place) <= PLACES and all(isinstance(value, str) for value in f.place.values()), f
        json.dumps(f.params, allow_nan=False)


def test_the_catalogue_is_the_table():
    assert {code: kind for code, (kind, _) in CATALOGUE.items()} == KINDS
    reached = {code for codes in [*CODES.values(), *(cause[2] for cause in CAUSES)] for code in codes}
    assert reached | set(ELSEWHERE) == set(KINDS)
    state = {"done": {"1": {"on": "2026-12-01", "by": "agent", "mark": "d91954a3", "found_ready": False}}}
    why = store.unwritten(state, "state/B3.toml")
    assert (why.code, say(why)) == ("state-not-read-back", "state/B3.toml: the text would not read back the same")


@pytest.mark.parametrize("name, change, rendered", [case[:3] for case in CASES], ids=[case[0] for case in CASES])
def test_each_code_is_planted(project, capsys, name, change, rendered):
    change(project)
    if rendered:
        assert ask(project, capsys, "render")[0] == 0
    found = ops.check(project)[1]
    fielded(found)
    assert [f.code for f in found] == CODES[name]
    if {KINDS[f.code] for f in found} == {"shape"}:
        assert ask(project, capsys, "render")[0] == 2




@pytest.mark.parametrize("edits, page, place, other", [case[1:] for case in NAMED], ids=[case[0] for case in NAMED])
def test_a_page_finding_names_a_place_and_its_neighbour(project, capsys, edits, page, place, other):
    """The value of the piece that first differs, the one before when the piece is the skeleton's, and the neighbour on
    the other side of that piece; the one that breaks the page is one of the two, or, with a delimiter dormant in
    another value, a third."""
    for rel, old, new in edits:
        swap(project, rel, old, new)
    assert ask(project, capsys, "render")[0] == 0
    found = ops.check(project)[1]
    assert [(f.code, f.file, f.place, f.params) for f in found] == [("value-changes-around", page, place, {"other": other})]


def test_an_empty_id_is_said_as_before(project, capsys):
    """An item whose `id` is empty is said at its place, which is empty: the file, then nothing, then the key."""
    swap(project, "roadmap/base.toml", 'id = "B4"', 'id = ""')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "- roadmap/base.toml: : `id` is empty" in out.splitlines(), out


def test_a_token_shaped_datum_breaks_no_page(project, capsys, monkeypatch):
    swap(project, "cards/B3.toml", 'proof = ["docs/readers.md"]', 'proof = ["VALUE0000ZZ"]')
    assert ask(project, capsys, "render")[0] == 0
    assert ops.check(project)[1] == []
    two = ["# Title\n\nVerified by VALUE0000ZZ VALUEQ0000ZZ (", V("alpha", "x.toml", {"key": "a"}), ")\n"]
    assert page_check.check_page("p.md", two) == []
    many = ["# Title\n\n"] + [part for n in range(10001) for part in ("- ", V("alpha", "x.toml", {"key": "a"}), "\n")]
    calls, real = [], page_check.draw
    monkeypatch.setattr(page_check, "draw", lambda text: (calls.append(1), real(text))[1])
    assert page_check.check_page("p.md", many) == []
    # Each value once, the skeleton and the page once: a token of five digits is a token, not a cause to draw again.
    assert len(calls) == 10001 + 2


# Texts of the package that hold a fixed part of a sentence of the catalogue, and why each is no sentence of a finding.
COINCIDENCES = {}


def literal(node):
    """The text of a literal, with each value of an f-string written `{}`; none for any other node."""
    if isinstance(node, ast.Constant) and isinstance(node.value, str):
        return node.value
    if isinstance(node, ast.JoinedStr):
        return "".join(part.value if isinstance(part, ast.Constant) else "{}" for part in node.values)
    return None


def test_a_sentence_is_made_only_in_findings():
    # the longest fixed part of each model, without the ": " that joins it to the place, which a part said apart lacks
    pieces = {code: max(re.split(r"\{[^}]*\}", model), key=len).strip(": ") for code, (_, model) in CATALOGUE.items()}
    pieces = {code: piece for code, piece in pieces.items() if len(piece) > 14 and " " in piece}
    hits = []
    for path in sorted(Path(aidd_notch.__file__).parent.glob("*.py")):
        if path.name == "findings.py":
            continue
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            text = literal(node)
            hits += [(path.name, code) for code, piece in pieces.items()
                     if text is not None and piece in text and (path.name, code) not in COINCIDENCES]
            name = getattr(node, "func", None)
            if isinstance(node, ast.Call) and getattr(name, "id", getattr(name, "attr", None)) == "say":
                hits += [(path.name, "say")] if path.name != "cli.py" else []
    assert hits == []






@pytest.mark.parametrize("rendered, edit", [m[1:2] + m[3:] for m in MISTAKES], ids=[m[0] for m in MISTAKES])
def test_json_says_what_the_text_says(project, capsys, rendered, edit, request):
    edit(project)
    if rendered:
        assert ask(project, capsys, "render")[0] == 0
    code, out = ask(project, capsys, "check")
    lines = out.splitlines()
    json_code, raw, err = as_json(project, capsys)
    assert json_code == code == 1 and not err and raw.isascii(), raw
    data = json.loads(raw)
    found = [Finding(**f) for f in data["findings"]]
    assert [f.code for f in found] == MISTAKEN[request.node.callspec.id]
    assert lines[0] == f"{data['title']}: {data['items']} items in {data['families']} families, {data['cards']} cards"
    assert lines[1].startswith("Pages: not looked at" if data["pages"] is None else f"Pages: {data['pages']} generated")
    assert [f"- {say(f)}" for f in found] == lines[3:] and data["format"] == 1
    assert {as_json(project, capsys, {"PYTHONHASHSEED": seed})[1] for seed in "123"} == {raw}


def test_json_says_nothing_when_check_cannot_run(project, capsys, monkeypatch):
    monkeypatch.setattr(ops.renderer, "unready", lambda: "no renderer here")
    code, raw, err = as_json(project, capsys)
    assert code == 2 and raw == b"" and "no renderer here" in err




def test_a_value_of_another_type_keeps_the_json(project, capsys):
    """Each key of each specification holding each kind of value that is not its own, an `id` that is a list or a table
    among them: the JSON still comes, with each place a text and the title null when it is not a text."""
    for (rel, path), spec in zip(TABLES, KEYS):
        text = (project / rel).read_text(encoding="utf-8")
        for key in spec:
            for other in OTHERS:
                data = tomllib.loads(text)
                table = data
                for step in path:
                    table = table[step]
                table[key] = other
                (project / rel).write_text(dumped(data), encoding="utf-8")
                code, raw, err = as_json(project, capsys)
                assert code in (0, 1) and raw.isascii() and not err, (rel, key, other, err)
                found = json.loads(raw)
                assert all(isinstance(v, str) for f in found["findings"] for v in f["place"].values()), (rel, key)
                assert found["title"] is None or isinstance(found["title"], str)
        (project / rel).write_text(text, encoding="utf-8")




@pytest.mark.parametrize("edit, args", [
    (None, ("status",)),
    (("roadmap/base.toml", 'depends_on = ["B1"]\nnot_to_do', 'depends_on = ["B1", "B4"]\nnot_to_do'), ("check",)),
    (("roadmap/base.toml", 'depends_on = ["B2", "B3"]', 'depends_on = ["B2", "\\u00c91"]'), ("check",)),
], ids=["status", "a cycle", "a value not in ASCII"])
def test_an_ascii_locale_breaks_nothing(project, edit, args):
    """With Python's defences off, a terminal that takes only ASCII gets the text as a UTF-8 one does, escaped."""
    if edit:
        swap(project, *edit)
    utf8 = said_in(project, {"PYTHONUTF8": "1"}, *args)
    ascii_ = said_in(project, ASCII, *args)
    assert ascii_[0] == utf8[0] in (0, 1) and not ascii_[2], ascii_
    assert ascii_[1] == utf8[1].decode("utf-8").encode("ascii", "backslashreplace"), ascii_[1]
    assert not utf8[1].isascii()


COMMANDS = [("status",), ("render",), ("marks",), ("step", "B3", "1", "--by", "agent"), ("close", "B1", "--again"),
            ("watch", "--rounds", "1")]


@pytest.mark.parametrize("setup, codes, unrooted, exits", [c[1:] for c in CAUSES], ids=[c[0] for c in CAUSES])
def test_a_known_cause_is_a_finding(project, capsys, setup, codes, unrooted, exits):
    """A file that cannot be read as text, or is not a regular file, is a finding in its place, in `check` and in its
    JSON alike; each command then exits as before a finding, and one refused leaves the state as it was."""
    if unrooted and os.geteuid() == 0:
        pytest.skip("root reads a file whatever its mode")
    prove(project, "B3", 1)
    setup(project)
    code, out = ask(project, capsys, "check")
    assert code == 1 and "Traceback" not in out, out
    json_code, raw, _ = as_json(project, capsys)
    found = [Finding(**f) for f in json.loads(raw)["findings"]]
    assert json_code == 1 and [f.code for f in found] == codes and [f"- {say(f)}" for f in found] == out.splitlines()[3:]
    for args, exit in zip(COMMANDS, exits):
        before = written(project)
        code = cli.entry(["--root", str(project), *args])
        out = capsys.readouterr()
        assert exit is None or (code == exit and "Traceback" not in out.err), (args, code, out)
        assert code != 2 or written(project) == before, args


def test_a_new_project_with_no_folders_draws_its_pages(project, capsys):
    for name in ("state", "cards", "pages"):
        shutil.rmtree(project / name)
    code, out = ask(project, capsys, "check")
    assert code == 1 and "pages/ROADMAP.md: MISSING PAGE: run `render`" in out, out
    assert ask(project, capsys, "status")[0] == 0 and ask(project, capsys, "render")[0] == 0
    assert ask(project, capsys, "check")[0] == 0




@pytest.mark.parametrize("args, boom, written_after", [
    (("check",), "rules.check", False), (("status",), "ops.standing", False), (("render",), "ops.build", False),
    (("marks",), "ops.mark", False), (("step", "B3", "1", "--by", "agent"), "ops.write_pages", True),
    (("close", "B1", "--again"), "ops.remarked", False), (("watch", "--rounds", "1"), "ops.write_pages", False),
], ids=["check", "status", "render", "marks", "step", "close", "watch"])
def test_the_unexpected_exits_3(project, tmp_path, args, boom, written_after):
    """A failure no one foresaw: exit 3, its traceback on stderr, nothing on stdout but what `watch` said before it, the
    lock let go, and the state as it was when the failure came before the write, written when it came after."""
    prove(project, "B3", 1)
    before = written(project)
    done = script(project, tmp_path, *args, boom=boom)
    assert done.returncode == 3 and "an injected failure" in done.stderr and "Traceback" in done.stderr, done
    assert done.stdout.startswith("watching ") if args[0] == "watch" else done.stdout == "", done.stdout
    assert not (project / ".aidd-notch.lock").exists() and (written(project) != before) == written_after


def test_each_way_to_run_the_package_exits_3(project, tmp_path):
    """`python -m aidd_notch` and `python -m aidd_notch.cli` exit 3 on a failure no one foresaw, as the script does, and
    the help says what 3 means."""
    (tmp_path / "boot").mkdir()
    (tmp_path / "boot" / "sitecustomize.py").write_text(BOOM, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(tmp_path / "boot"), "BOOM": "ops.standing"}
    for module in ("aidd_notch", "aidd_notch.cli"):
        done = subprocess.run([sys.executable, "-m", module, "--root", str(project), "status"], env=env,
                              capture_output=True, text=True)
        assert done.returncode == 3 and "an injected failure" in done.stderr, (module, done)
    assert "3 when a failure no one foresaw stopped it" in " ".join(script(project, tmp_path, "--help").stdout.split())


def test_what_is_no_failure_keeps_its_exit(project, tmp_path):
    """An unknown command is argparse's 2, and Ctrl+C stops the command as it always did."""
    assert script(project, tmp_path, "bogus").returncode == 2
    assert script(project, tmp_path, "status", boom="ops.standing", boom_with="KeyboardInterrupt").returncode == 130


BIG = "".join(f"key{n} = 1\n" for n in range(2000))


def test_a_closed_stream_keeps_the_code(project, tmp_path):
    """A reader that closes its end before the first write (`check | head`), and a stream closed before the command
    starts (`>&-`, `2>&-`, both): each command exits with its code, and nothing that is stderr's comes to stdout. A
    `watch` with no end stops when its reader goes."""
    for setup, args, code in ((None, ("check",), 0), (None, ("status",), 0), (None, ("watch", "--rounds", "2"), 0),
                              (None, ("watch",), 0), ("roadmap/base.toml", ("check",), 1),
                              ("roadmap/map.toml", ("check",), 1)):
        if setup:
            (project / setup).write_text((project / setup).read_text(encoding="utf-8") + BIG, encoding="utf-8")
        read, write = os.pipe()
        os.close(read)
        done = subprocess.run([shutil.which("aidd-notch"), "--root", str(project), *args], stdout=write,
                              stderr=subprocess.PIPE, text=True, timeout=20)
        os.close(write)
        assert done.returncode == code and done.stderr == "", (args, done)
    shutil.rmtree(project)
    shutil.copytree(EXAMPLE, project)
    for shell in (">&-", "2>&-", ">&- 2>&-"):
        for args in (("check",), ("status",), ("marks",), ("render",), ("watch", "--rounds", "1")):
            assert script(project, tmp_path, *args, shell=shell).returncode == 0, (shell, args)
    for args, code, boom in ((("step", "Z9", "1", "--by", "agent"), 2, ""), (("bogus",), 2, ""), (("status",), 3, "ops.standing")):
        done = script(project, tmp_path, *args, boom=boom, shell="2>&-")
        assert done.returncode == code and done.stdout == "", (args, done)
    assert json.loads(script(project, tmp_path, "check", "--json", shell="2>&-").stdout)["format"] == 1
