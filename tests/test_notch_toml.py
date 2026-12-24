"""A project's `notch.toml`: its shape, a finding of shape for each way it is wrong, and the folders it gives, which
every command reads and writes, and no other. The marks never depend on it."""
import json
import re
import shutil

import pytest
from conftest import EXAMPLE, ask, prove, put, swap
from test_findings import fielded

from aidd_notch import cli, ops, repos, store
from aidd_notch.labels import LABELS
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
    ("a language out of form", b'language = "english"\n', "out-of-form"),
    ("a language of another kind", b"language = 1\n", "wrong-kind"),
    ("a label of no key", b'[labels]\ncolour = "x"\n', "label-unknown"),
    ("a label with a slot it does not have", b'[labels]\ncan_start = "can start {date}"\n', "label-slots"),
    ("a label without its slot", b'[labels]\ndone_on = "done"\n', "label-slots"),
    ("a label with its slot twice", b'[labels]\ndone_on = "done on {date}, {date}"\n', "label-slots"),
    ("a slot with an attribute", b'[labels]\ndone_on = "done on {date.x}"\n', "label-slots"),
    ("a slot converted", b'[labels]\ndone_on = "done on {date!r}"\n', "label-slots"),
    ("a slot by number", b'[labels]\ndone_on = "done on {0}"\n', "label-slots"),
    ("a slot with no name", b'[labels]\ndone_on = "done on {}"\n', "label-slots"),
    ("a slot with a format", b'[labels]\ndone_on = "done on {date:>5}"\n', "label-slots"),
    ("a brace alone", b'[labels]\ncan_start = "can start }"\n', "label-slots"),
    ("an empty label", b'[labels]\ncan_start = ""\n', "text-empty"),
    ("a label of two lines", b'[labels]\ncan_start = "can\\nstart"\n', "text-lines"),
    ("a label with an invisible character", b'[labels]\ncan_start = "can\\u200bstart"\n', "text-unseen"),
    ("a label with a space at an end", b'[labels]\ncan_start = "can start "\n', "label-spaced"),
    ("a label of another kind", b"[labels]\ncan_start = 1\n", "wrong-kind"),
    ("labels that are no table", b"labels = 1\n", "wrong-kind"),
    ("a repository with an unknown key", b'[[repo]]\nname = "shelf"\npath = "."\nurl = "x"\n', "unknown-key"),
    ("a repository with no path", b'[[repo]]\nname = "shelf"\n', "key-missing"),
    ("a repository's name out of form", b'[[repo]]\nname = "my shelf"\npath = "."\n', "out-of-form"),
    ("a repository twice", b'[[repo]]\nname = "shelf"\npath = "."\n[[repo]]\nname = "shelf"\npath = "."\n',
     "repo-twice"),
    ("a repository's path absolute", b'[[repo]]\nname = "shelf"\npath = "/srv/shelf"\n', "out-of-form"),
    ("repositories that are no list of tables", b'repo = "shelf"\n', "wrong-kind"),
    ("a star", b'[labels]\ncan_start = "can *start"\n', "label-character"),
    ("an underscore", b'[labels]\ncan_start = "can_start"\n', "label-character"),
    ("a backtick", b'[labels]\ncan_start = "can `start"\n', "label-character"),
    ("a bracket", b'[labels]\ncan_start = "can [start"\n', "label-character"),
    ("a closing bracket", b'[labels]\ncan_start = "can ]start"\n', "label-character"),
    ("an angle", b'[labels]\ncan_start = "can <start"\n', "label-character"),
    ("a closing angle", b'[labels]\ncan_start = "can >start"\n', "label-character"),
    ("a hash", b'[labels]\ncan_start = "can #start"\n', "label-character"),
    ("a backslash", b'[labels]\ncan_start = "can \\\\start"\n', "label-character"),
    ("an ampersand", b'[labels]\ncan_start = "can &start"\n', "label-character"),
    ("a tilde", b'[labels]\ncan_start = "can ~start"\n', "label-character"),
    ("a bar", b'[labels]\ncan_start = "can |start"\n', "label-character"),
    ("a slash", b'[labels]\ncan_start = "can /start"\n', "label-character"),
    ("an at", b'[labels]\ncan_start = "can @start"\n', "label-character"),
    ("two spaces", b'[labels]\ncan_start = "can  start"\n', "label-spaces"),
    ("a digit first", b'[labels]\ncan_start = "1 can start"\n', "label-start"),
    ("a dash first", b'[labels]\ncan_start = "-can start"\n', "label-start"),
    ("too long", b'[labels]\ncan_start = "can aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"\n', "text-over-ceiling"),
    ("www in any case", b'[labels]\ncan_start = "can WwW start"\n', "label-www"),
    ("an ignorable U+034F", b'[labels]\ncan_start = "can\\U0000034fstart"\n', "label-ignorable"),
    ("an ignorable U+115F", b'[labels]\ncan_start = "can\\U0000115fstart"\n', "label-ignorable"),
    ("an ignorable U+17B4", b'[labels]\ncan_start = "can\\U000017b4start"\n', "label-ignorable"),
    ("an ignorable U+180B", b'[labels]\ncan_start = "can\\U0000180bstart"\n', "label-ignorable"),
    ("an ignorable U+180F", b'[labels]\ncan_start = "can\\U0000180fstart"\n', "label-ignorable"),
    ("an ignorable U+3164", b'[labels]\ncan_start = "can\\U00003164start"\n', "label-ignorable"),
    ("an ignorable U+FE00", b'[labels]\ncan_start = "can\\U0000fe00start"\n', "label-ignorable"),
    ("an ignorable U+FFA0", b'[labels]\ncan_start = "can\\U0000ffa0start"\n', "label-ignorable"),
    ("an ignorable U+E0100", b'[labels]\ncan_start = "can\\U000e0100start"\n', "label-ignorable"),
    ("a slot first and a dot", b'[labels]\nitems_done = "{n}. {done}"\n', "label-list"),
    ("a slot first and a parenthesis", b'[labels]\nof_steps = "{done}) de {total}"\n', "label-list"),
]


def test_a_label_may_start_with_a_slot(project):
    put(project, "notch.toml", '[labels]\nof_steps = "{done} of {total} steps"\n')
    assert ops.check(project)[1] == []


@pytest.mark.parametrize("language", ["en", "EN", "en-GB", "en-x-test"])
def test_english_in_any_case_needs_no_label(project, language):
    put(project, "notch.toml", f'language = "{language}"\n')
    assert ops.check(project)[1] == []


@pytest.mark.parametrize("language", ["es", "es-419", "zh-Hant", "sr-Latn"])
def test_another_language_gives_every_label(project, capsys, language):
    """A label missing in another language is a finding of no shape: it stops nothing, and the page draws the English
    until the project gives it."""
    put(project, "notch.toml", f'language = "{language}"\n')
    found = ops.check(project)[1]
    assert {f.code for f in found} == {"label-missing"} and len(found) == len(LABELS), found
    assert {f.place["label"] for f in found} == set(LABELS)
    fielded(found)
    assert ask(project, capsys, "render")[0] == 0 and ask(project, capsys, "status")[0] == 0
    put(project, "notch.toml", f'language = "{language}"\n[labels]\n' + "".join(
        f'{key} = "{text}"\n' for key, text in LABELS.items()))
    assert ops.check(project)[1] == []


REPOS = '[[repo]]\nname = "shelf"\npath = "."\n\n[[repo]]\nname = "my.repo"\npath = "../my.repo"\n'


def test_repos_are_declared_and_each_is_reached(project, capsys, monkeypatch):
    """With `[[repo]]`, a card names only a repository it declares, a name with a dot included; `close` asks each one's
    git, in its folder, and refuses a commit when it does not answer; `check` runs no git."""
    monkeypatch.setattr(repos, "git", lambda *args, **kwargs: pytest.fail("check ran git"))
    put(project, "notch.toml", REPOS)
    assert ops.check(project)[1] == []
    swap(project, "cards/B3.toml", 'repos = ["shelf"]', 'repos = ["shelf", "my.repo", "elsewhere"]')
    assert ask(project, capsys, "render")[0] == 0
    found = [(f.code, f.file, f.params) for f in ops.check(project)[1]]
    assert found == [("repo-undeclared", "cards/B3.toml", {"repo": "elsewhere"})], found
    swap(project, "cards/B3.toml", 'repos = ["shelf", "my.repo", "elsewhere"]', 'repos = ["shelf", "my.repo"]')
    monkeypatch.undo()
    for n in (1, 2, 3):
        prove(project, "B3", n)
        assert ask(project, capsys, "step", "B3", str(n), "--by", "agent")[0] == 0
    code, out = ask(project, capsys, "close", "B3", "--by", "author", "--commit", "shelf@1234567", "--commit",
                    "my.repo@1234567")
    for name, place in (("shelf", project), ("my.repo", project / "../my.repo")):
        assert code == 2 and f"- {name}@1234567: its repository cannot be reached: git cannot be asked from {place}" in out, out



@pytest.mark.parametrize("data, code", [w[1:] for w in WRONG], ids=[w[0] for w in WRONG])
def test_a_wrong_notch_toml_is_a_finding(project, capsys, data, code):
    (project / "notch.toml").write_bytes(data)
    found = ops.check(project)[1]
    assert [f.code for f in found] == [code] and found[0].file == "notch.toml", found
    fielded(found)
    assert ask(project, capsys, "render")[0] == 2


def unreached(root):
    """A `notch.toml` that links to a file not there, as one in a submodule not fetched."""
    (root / "notch.toml").unlink()
    (root / "notch.toml").symlink_to("shared/notch.toml")


@pytest.mark.parametrize("wrong, kind", [
    (lambda root: put(root, "notch.toml", SETTINGS + '\n[labels]\ncard = "card*"\n'), "label-character"),
    (unreached, "file-unreadable")], ids=["a label out of its form", "a link to nothing"])
def test_a_wrong_notch_toml_leaves_every_folder_unread(moved, capsys, wrong, kind):
    """While `notch.toml` has a finding, no folder is read, neither those it gives nor today's: every command says only
    its findings, and nothing names one of today's folders."""
    wrong(moved)
    for args, code in ((("check",), 1), (("check", "--json"), 1), (("render",), 2), (("status",), 2),
                       (("watch", "--rounds", "1"), 0)):
        done, out = said(moved, capsys, *args)
        assert done == code and not TODAY.search(out) and not re.search(r"\b(roadmap|cards|state)/\*", out), (args, out)
    rm, found, pages = ops.check(moved)
    assert [(f.code, f.file) for f in found] == [(kind, "notch.toml")] and pages is None
    assert not (rm.map or rm.items or rm.cards or rm.states)
    assert all((moved / rel).read_text(encoding="utf-8") == text for rel, text in DECOYS.items())


def test_the_second_example_reads_only_its_folders(tmp_path, capsys):
    """The second example's folders have other names than today's: with a decoy at each of today's, every command
    reads and writes its own, and nothing names one of today's."""
    root = shutil.copytree(EXAMPLE.parent / "estante", tmp_path / "estante")
    for rel, text in DECOYS.items():
        put(root, rel, text)
    for args, code in ((("check",), 0), (("render",), 0), (("status",), 0), (("marks",), 0),
                       (("close", "B1", "--again"), 0), (("watch", "--rounds", "1"), 0), (("check", "--json"), 0)):
        done, out = said(root, capsys, *args)
        assert done == code and not TODAY.search(out), (args, out)
    assert all((root / rel).read_text(encoding="utf-8") == text for rel, text in DECOYS.items())
    pages = sorted((root / "paginas").rglob("*.md"))
    for page in pages:
        assert not TODAY.search(page.read_text(encoding="utf-8")), page
        for link in re.findall(r"\]\(([^)#:]+\.md)\)", page.read_text(encoding="utf-8")):
            assert (page.parent / link).resolve() in [p.resolve() for p in pages], (page, link)


def test_a_label_is_placed_and_said_alike(project):
    """Each finding on a label has the place `{label: key}`, and its sentence says the key as `labels.<key>`."""
    put(project, "notch.toml", '[labels]\ndone_on = 3\ncan_start = ""\ncolour = "x"\n')
    assert [(f.code, f.place, say(f)) for f in store.settings(project)[1]] == [
        ("wrong-kind", {"label": "done_on"}, "notch.toml: `labels.done_on` is not of the expected kind (str)"),
        ("text-empty", {"label": "can_start"}, "notch.toml: `labels.can_start` is empty"),
        ("label-unknown", {"label": "colour"}, "notch.toml: labels.colour: is no label of the catalogue")]


def test_a_finding_on_a_repository_or_a_path_says_which(project):
    """A finding on a repository says which, by its number among them; one on a path says its table."""
    put(project, "notch.toml", '[paths]\nnotes = "n"\n\n[[repo]]\npath = "."\n\n[[repo]]\npath = "x"\n')
    assert [(f.code, f.place, say(f)) for f in store.settings(project)[1]] == [
        ("unknown-key", {"table": "paths", "key": "notes"}, "notch.toml: [paths]: unknown key `notes`"),
        ("key-missing", {"repo": "1", "key": "name"}, "notch.toml: repo 1: `name` is missing"),
        ("key-missing", {"repo": "2", "key": "name"}, "notch.toml: repo 2: `name` is missing")]
