"""The findings as they are said: each kind `check` gives, and each reason `close` refuses a commit for, with its exact
line, so that what carries a finding to the edge can change without changing a letter of what a person reads."""
import ast
import datetime
import json
import os
import re
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest
from codes import CODES, ELSEWHERE, KINDS
from conftest import ask, git, prove, swap
from planted import CASES
from test_example import MISTAKES

import aidd_notch
from aidd_notch import cli, model, ops, page_check, repos, store
from aidd_notch.findings import CATALOGUE, Finding, say
from aidd_notch.pages import V

# the closed keys of a finding's place
PLACES = {"family", "left", "item", "step", "read", "tick", "closed", "key", "entry", "source"}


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


ONE = ["# Title\n\n- ", V("alpha", "x.toml", {"key": "a"}), "\n"]
NONE = ["# Title\n\nSome text of the generator.\n"]
UNREACHED = [
    ("a token drawn away", lambda html, n: re.sub(r"VALUEQ*\d+ZZ", "", html, count=1), ONE, "value-count",
     "p.md: the page's skeleton does not show each value once"),
    ("text past the page's end", lambda html, n: html + "<p>more</p>\n" if n == 2 else html, NONE, "page-holds-more",
     "p.md: the page holds more than the skeleton and the values"),
    ("a page that differs at its start", lambda html, n: "<p>x</p>\n" + html if n == 2 else html, NONE, "page-differs",
     "p.md: the generator's text: on the page the value does not appear as written: it changes what stands around it"),
]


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
    assert {code for codes in CODES.values() for code in codes} | set(ELSEWHERE) == set(KINDS)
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


DO = 'do = "Model the reader: name and document, with no repeated document."'
TITLE = 'title = "Base: the catalog and the loan"'
LEFT = [("roadmap/map.toml", 'was = "a phone app for the readers"', 'was = "kept in roadmap/*.toml"'),
        ("roadmap/map.toml", 'went = "withdrawn: the library serves at the desk, and the site already works well on a '
                             'phone"', 'went = "and in cards/*.toml"')]
NAMED = [
    ("a family's title that escapes its link", [("roadmap/map.toml", TITLE, TITLE[:-1] + '\\\\"')], "pages/ROADMAP.md",
     {"source": "roadmap/map.toml", "key": "about"}, {"file": "roadmap/map.toml", "place": {"family": "base", "key": "title"}}),
    ("a step that takes the next term's code", [("cards/B3.toml", DO, 'do = "a ``b"')], "pages/cards/B3.md",
     {"source": "cards/B3.toml", "step": "2", "key": "proof_has", "entry": "1"},
     {"file": "cards/B3.toml", "place": {"step": "2", "key": "do"}}),
    ("a delimiter dormant in another value", LEFT, "pages/ROADMAP.md", {"source": "roadmap/map.toml", "left": "X1", "key": "was"},
     {"file": "roadmap/map.toml", "place": {"family": "delivery", "key": "about"}}),
]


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


def test_a_token_shaped_datum_breaks_no_page(project, capsys):
    swap(project, "cards/B3.toml", 'proof = ["docs/readers.md"]', 'proof = ["VALUE0000ZZ"]')
    assert ask(project, capsys, "render")[0] == 0
    assert ops.check(project)[1] == []
    two = ["# Title\n\nVerified by VALUE0000ZZ VALUEQ0000ZZ (", V("alpha", "x.toml", {"key": "a"}), ")\n"]
    assert page_check.check_page("p.md", two) == []
    many = ["# Title\n\n"] + [part for n in range(10001) for part in ("- ", V("alpha", "x.toml", {"key": "a"}), "\n")]
    assert page_check.check_page("p.md", many) == []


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


# The codes each mistake of `test_example.py` gives, in order.
MISTAKEN = {"a key with the wrong name": ["unknown-key", "key-missing"],
            "a dependency that is no item": ["depends-on-no-item"], "a cycle of dependencies": ["cycle", "stale-card", "started-before"],
            "a page edited by hand": ["page-stale"], "an item changed after its card was written": ["stale-card"],
            "a step ticked without its proof": ["proof-without-term"],
            "a value that hides text on the page": ["value-raw-html"]}


def as_json(root, capsys, *env):
    """`check --json` on the root: in this process, or, with an environment, in one of its own."""
    if not env:
        code = cli.main(["--root", str(root), "check", "--json"])
        said = capsys.readouterr()
        return code, said.out.encode(), said.err
    done = subprocess.run([sys.executable, "-m", "aidd_notch", "--root", str(root), "check", "--json"],
                          env={**os.environ, **env[0]}, capture_output=True)
    return done.returncode, done.stdout, done.stderr.decode()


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


def dumped(table: dict) -> str:
    """A table as TOML text, as the tests' files need it: values, then each table and each list of tables."""
    def value(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return {"nan": "nan", "inf": "inf"}.get(repr(v), repr(v))
        if isinstance(v, list):
            return "[" + ", ".join(value(x) for x in v) + "]"
        if isinstance(v, dict):
            return "{ " + ", ".join(f'"{k}" = {value(x)}' for k, x in v.items()) + " }"
        return json.dumps(v) if isinstance(v, str) else v.isoformat()
    plain = [f'"{k}" = {value(v)}' for k, v in table.items() if not isinstance(v, dict) and not
             (isinstance(v, list) and v and all(isinstance(x, dict) for x in v))]
    tables = [f'\n["{k}"]\n' + "".join(f'"{n}" = {value(x)}\n' for n, x in v.items())
              for k, v in table.items() if isinstance(v, dict)]
    lists = [f'\n[["{k}"]]\n' + "".join(f'"{n}" = {value(x)}\n' for n, x in row.items())
             for k, v in table.items() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) for row in v]
    return "\n".join(plain) + "\n" + "".join(tables + lists)


# Where each key of each specification lives in the example: the file, and the path to its table there.
TABLES = [("roadmap/map.toml", ()), ("roadmap/map.toml", ("family", 0)), ("roadmap/map.toml", ("left", 0)),
          ("roadmap/base.toml", ("item", 3)), ("roadmap/base.toml", ("item", 4)), ("cards/B2.toml", ()),
          ("cards/B2.toml", ("read", 0)), ("cards/B2.toml", ("step", 0)), ("state/B2.toml", ()),
          ("state/B2.toml", ("done", "1")), ("state/B1.toml", ("closed",))]
KEYS = [model.MAP, model.FAMILY, model.LEFT, model.ITEM, model.ITEM, model.CARD, model.READ, model.STEP, model.STATE,
        model.TICK, model.CLOSING]
OTHERS = [[1], {"a": 1}, datetime.date(2026, 1, 1), 1, 1.5, float("nan"), float("inf"), True]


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


ASCII = {"LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}


def said_in(root, env, *args):
    """A command in a process of its own, with the given environment and no encoding forced on its streams."""
    mine = {key: value for key, value in os.environ.items() if key not in ("PYTHONIOENCODING", "LC_CTYPE")}
    done = subprocess.run([sys.executable, "-m", "aidd_notch", "--root", str(root), *args], env={**mine, **env},
                          capture_output=True)
    return done.returncode, done.stdout, done.stderr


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
