"""A project's `notch.toml`: its shape, a finding of shape for each way it is wrong, and the folders it gives, which
every command reads and writes, and no other. The marks never depend on it."""
import json
import re

import pytest
from conftest import EXAMPLE, ask, prove, put, swap

from aidd_notch import cli, ops
from aidd_notch.findings import say

GIVEN = {"roadmap": "plano", "cards": "fichas", "state": "estado", "pages": "site/plan"}
SETTINGS = "[paths]\n" + "".join(f'{key} = "{value}"\n' for key, value in GIVEN.items())
# a file at today's name, which would be a finding if it were read, and whose bytes are compared after
DECOYS = {"roadmap/map.toml": "not TOML [\n", "cards/B2.toml": "not TOML [\n", "state/B2.toml": "not TOML [\n",
          "pages/ROADMAP.md": "a decoy\n"}
# a path of the data under today's names, or one under today's pages: what nothing may say once the folders are given
TODAY = re.compile(r"(?<![\w/.])(roadmap|cards|state)/[\w.-]+\.toml|(?<![\w/.])pages/")


@pytest.fixture
def moved(project):
    """The example with its folders given other names, and a decoy at each of today's."""
    for old, new in GIVEN.items():
        (project / new).parent.mkdir(parents=True, exist_ok=True)
        (project / old).rename(project / new)
    for rel, text in DECOYS.items():
        put(project, rel, text)
    put(project, "notch.toml", SETTINGS)
    return project


def said(root, capsys, *args):
    code = cli.entry(["--root", str(root), *args])
    out = capsys.readouterr()
    return code, out.out + out.err


def test_the_paths_given_are_the_only_ones_read(moved, capsys):
    prove(moved, "B3", 1)
    for args, code in ((("render",), 0), (("check",), 0), (("check", "--json"), 0), (("status",), 0), (("marks",), 0),
                       (("step", "B3", "1", "--by", "agent"), 0), (("close", "B1", "--again"), 0),
                       (("watch", "--rounds", "1"), 0), (("step", "B2", "3", "--by", "agent"), 2)):
        done, out = said(moved, capsys, *args)
        assert done == code and not TODAY.search(out), (args, out)
    assert all((moved / rel).read_text(encoding="utf-8") == text for rel, text in DECOYS.items())
    pages = sorted((moved / "site" / "plan").rglob("*.md"))
    assert len(pages) == 7 and not any(TODAY.search(page.read_text(encoding="utf-8")) for page in pages)
    for page in pages:
        for link in re.findall(r"\]\(([^)#:]+\.md)\)", page.read_text(encoding="utf-8")):
            assert (page.parent / link).resolve() in [p.resolve() for p in pages], (page, link)


PLANTED = [
    ("plano/map.toml", 'title = "Shelf: roadmap"', 'title = "Shelf: roadmap"\nkey = 1', "plano/map.toml"),
    ("plano/base.toml", 'id = "B4"', 'id = "B4"\nkey = 1', "plano/base.toml"),
    ("fichas/B2.toml", 'item_mark = "a7d58aea"', 'item_mark = "00000000"', "fichas/B2.toml"),
    ("estado/B2.toml", "1 = { on", "1 = {on", "estado/B2.toml"),
    ("plano/map.toml", 'about = "Shelf is', 'about = "<b>x</b> Shelf is', "plano/map.toml"),
    ("plano/base.toml", 'note = "until', 'note = "<b>x</b> until', "plano/base.toml"),
    ("fichas/B3.toml", 'do = "Model the reader', 'do = "Model the `reader', "fichas/B3.toml"),
    ("fichas/B2.toml", 'do = "Withdraw a book', 'do = "<b>x</b> Withdraw a book', "fichas/B2.toml"),
]


@pytest.mark.parametrize("rel, old, new, source", PLANTED, ids=[f"{p[0]} {p[2][:12]}" for p in PLANTED])
def test_a_finding_names_the_folders_given(moved, capsys, rel, old, new, source):
    """A finding of each kind of file, and a page's of each place a value comes from (the map, a family's item, a card
    on its page and on STANDING), names the folders given, in its text and in its JSON."""
    swap(moved, rel, old, new)
    cli.entry(["--root", str(moved), "render"])
    capsys.readouterr()
    found = ops.check(moved)[1]
    assert found and all(f.file.startswith(("plano/", "fichas/", "estado/", "site/plan/")) for f in found), found
    assert any(source in (f.file, f.place.get("source")) for f in found), found
    text = "\n".join(say(f) for f in found) + json.dumps([f.place | f.params for f in found])
    assert not TODAY.search(text), text


def test_marks_ignore_the_settings(moved, capsys):
    """The marks of the items and of the files to read are those of their data, wherever the folders are."""
    code, out = said(moved, capsys, "marks")
    _, today = said(EXAMPLE, capsys, "marks")
    assert code == 0 and [line.split("  (")[0] for line in out.splitlines()] == [
        line.split("  (")[0] for line in today.splitlines()]


# Each way a `notch.toml` holds its paths wrong, and the code of its finding of shape.
WRONG = [
    ("not TOML", b"[paths\n", "not-toml"), ("not UTF-8", b"\xff\n", "file-unreadable"),
    ("an unknown key", b"colour = 1\n", "unknown-key"), ("an unknown path", b"[paths]\nnotes = \"n\"\n", "unknown-key"),
    ("an absolute path", b"[paths]\npages = \"/tmp/p\"\n", "out-of-form"),
    ("a path that climbs", b"[paths]\npages = \"../p\"\n", "out-of-form"),
    ("the root", b"[paths]\npages = \".\"\n", "out-of-form"), ("an empty path", b"[paths]\npages = \"\"\n", "text-empty"),
    ("a part with a dot first", b"[paths]\npages = \"site/.p\"\n", "out-of-form"),
    ("a path not in ASCII", "[paths]\npages = \"p\u00e1ginas\"\n".encode(), "out-of-form"),
    ("two paths the same", b"[paths]\ncards = \"data\"\nstate = \"data\"\n", "folders-overlap"),
    ("two paths the same but for case", b"[paths]\ncards = \"Data\"\nstate = \"data\"\n", "folders-overlap"),
    ("a path inside another", b"[paths]\nroadmap = \"data\"\ncards = \"data/cards\"\n", "folders-overlap"),
    ("a date", b"[paths]\npages = 2026-01-01\n", "wrong-kind"), ("a list", b"[paths]\npages = [\"p\"]\n", "wrong-kind"),
    ("a number", b"[paths]\npages = 1\n", "wrong-kind"), ("paths that are no table", b"paths = 1\n", "wrong-kind"),
]


@pytest.mark.parametrize("data, code", [w[1:] for w in WRONG], ids=[w[0] for w in WRONG])
def test_a_wrong_notch_toml_is_a_finding(project, capsys, data, code):
    (project / "notch.toml").write_bytes(data)
    found = ops.check(project)[1]
    assert [f.code for f in found] == [code] and found[0].file == "notch.toml", found
    assert ask(project, capsys, "render")[0] == 2
