"""What `render`, `step` and `close` write and delete: only the pages' paths, never through a link nor over a folder, and
nothing at all, the state included, when something stands in their way, which `check` says first."""
import os
import shutil

import pytest
from conftest import EXAMPLE, ask, prove, put, swap

from aidd_notch import ops, store
from aidd_notch.pages import build

WAY = {"path-link", "path-not-folder", "path-folder", "partial-in-the-way", "pages-folder-unreadable",
       "pages-entry-unreadable"}
WRITES = [("render",), ("step", "B3", "1", "--by", "agent"), ("close", "B1", "--again")]


def snapshot(root):
    """The bytes of each file of the pages, the cards and the state, read without following a link."""
    return {path.relative_to(root).as_posix(): path.read_bytes() for folder in ("pages", "cards", "state")
            for path in sorted((root / folder).rglob("*")) if path.is_file() and not path.is_symlink()}


def paths(root):
    """Each path a write goes through, from `build()` and the cards: a part of a page of each kind, the folders `render`
    lists, the state of a card with a state and of one without, and the `.partial` of each file."""
    pages = sorted(build(store.Roadmap(root)))
    kinds = [next(p for p in pages if p.endswith(end)) for end in ("ROADMAP.md", "STANDING.md")]
    kinds += [next(p for p in pages if p.startswith(start)) for start in ("pages/roadmap/", "pages/cards/")]
    files = kinds + ["state/B2.toml", "state/B3.toml"]
    return ["pages", "pages/roadmap", "pages/cards", "state"], files + [f"{file}.partial" for file in files]


def obstacle(root, outside, rel, what):
    path = root / rel
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    else:
        path.unlink(missing_ok=True)
    path.parent.mkdir(parents=True, exist_ok=True)
    {"a link out": lambda: path.symlink_to(outside, target_is_directory=True),
     "a link in": lambda: path.symlink_to(root / "docs", target_is_directory=True),
     "a file": lambda: path.write_text("x\n", encoding="utf-8"),
     "a folder": lambda: path.mkdir()}[what]()


FOLDERS, FILES = paths(EXAMPLE)
CASES = [(rel, what) for rel in FOLDERS + FILES for what in ("a link out", "a link in", "a file", "a folder")]


def refused(rel, what):
    """Whether a thing stands in a write's way: a link anywhere, a file where a folder should be, a folder where a file
    should be. A state's file, or the state's folder, that is not what it should be is a finding of shape first, which
    every write refuses already."""
    if rel in ("state/B2.toml", "state/B3.toml") or (rel, what) in (("state", "a file"), ("state", "a link out")):
        return None
    return what.startswith("a link") or (what == "a file") == (rel in FOLDERS)


@pytest.mark.parametrize("rel, what", CASES, ids=[f"{what} at {rel}" for rel, what in CASES])
def test_render_deletes_only_its_pages(project, capsys, tmp_path, rel, what):
    """`check` says each thing in a write's way, with the words of the refusal, if and only if `render`, `step` and
    `close` refuse; a refusal writes nothing, the state included, and the file outside the root stays."""
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "B9.md").write_text("someone else's\n", encoding="utf-8")
    prove(project, "B3", 1)
    obstacle(project, outside, rel, what)
    found = ops.check(project)[1]
    way = [f for f in found if f.code in WAY]
    before, beyond = snapshot(project), {p.name: p.read_bytes() for p in outside.iterdir()}
    assert refused(rel, what) in (None, bool(way)), way
    for args in WRITES:
        code, out = ask(project, capsys, *args)
        assert ("stands in the way" in out) == bool(way), (args, code, out, way)
        if way:
            assert code == 2 and snapshot(project) == before and all(f.file in out for f in way), (args, out)
    assert {p.name: p.read_bytes() for p in outside.iterdir()} == beyond


def test_a_project_without_a_card_refuses_a_link_at_the_folder_of_the_cards(project, capsys, tmp_path):
    """With no card, no page goes under the cards' folder of the pages, and a link there still stands in a write's way:
    through it, `render` would list another folder and delete a file of a page's form there."""
    for folder in ("cards", "state"):
        for path in (project / folder).iterdir():
            path.unlink()
    assert ask(project, capsys, "render")[0] == 0
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "B9.md").write_text("someone else's\n", encoding="utf-8")
    obstacle(project, outside, "pages/cards", "a link out")
    assert not [page for page in build(store.Roadmap(project)) if page.startswith("pages/cards/")]
    assert [(f.code, f.file) for f in ops.check(project)[1] if f.code in WAY] == [("path-link", "pages/cards")]
    before = snapshot(project)
    code, out = ask(project, capsys, "render")
    assert code == 2 and "- pages/cards: stands in the way of a write" in out and snapshot(project) == before, out
    assert (outside / "B9.md").read_text(encoding="utf-8") == "someone else's\n"


@pytest.mark.parametrize("rel", ["pages", "pages/roadmap"])
def test_a_file_where_a_folder_of_the_pages_should_be_is_said_once(project, capsys, tmp_path, rel):
    """A file where a folder of the pages should be is said once, by `check` and by the refusal alike: the folders it
    keeps from being listed add nothing."""
    obstacle(project, tmp_path, rel, "a file")
    assert [(f.code, f.file) for f in ops.check(project)[1] if f.code in WAY] == [("path-not-folder", rel)]
    code, out = ask(project, capsys, "render")
    assert code == 2 and [line for line in out.splitlines() if line.startswith("- ")] == [
        f"- {rel}: stands in the way of a write: a file where a folder should be"], out


def test_render_leaves_what_is_no_page(project, capsys):
    """A file that is no page stays, and `check` names it as before; a name that starts with a dot stays unnamed."""
    planted = ["pages/notes.txt", "pages/.DS_Store", "pages/.x/y", "pages/cards/._B2.md", "cards/._B2.toml",
               "state/._B2.toml"]
    for rel in planted:
        put(project, rel, "kept\n")
    assert ask(project, capsys, "render")[0] == 0
    assert all((project / rel).read_text(encoding="utf-8") == "kept\n" for rel in planted)
    assert [(f.code, f.file) for f in ops.check(project)[1]] == [("file-not-page", "pages/notes.txt")]


def there(root, rel):
    """Whether a file is at a path by its own name: on a disk that does not tell `roadmap.md` from `ROADMAP.md`, the
    page written there would answer for the leftover it took the place of."""
    path = root / rel
    return path.parent.is_dir() and path.name in os.listdir(path.parent)


def test_check_tells_what_render_deletes_from_what_it_keeps(project, capsys):
    """Of each file in the pages' folder that the data does not generate, `check` says whether `render` deletes it, as
    one of a page's form, or its `.partial`, right in a folder it lists, or keeps it; and `render` does just that."""
    put(project, "notch.toml", '[paths]\npages = "site"\n')
    goes = ["site/roadmap.md", "site/roadmap/notizen.md", "site/cards/K9.md", "site/cards/B2.md.partial"]
    stays = ["site/handbuch.md", "site/cards/liesmich.txt", "site/bilder/logo.png", "site/roadmap/alt/base.md",
             "site/cards/B2.toml"]
    for rel in goes + stays:
        put(project, rel, "by hand\n")
    said = {f.file: f.code for f in ops.check(project)[1] if f.code in ("page-extra", "file-not-page")}
    assert said == {**dict.fromkeys(goes, "page-extra"), **dict.fromkeys(stays, "file-not-page")}, said
    assert ask(project, capsys, "render")[0] == 0
    assert [rel for rel in goes + stays if there(project, rel)] == stays
    assert sorted((f.code, f.file) for f in ops.check(project)[1]) == [("file-not-page", rel) for rel in sorted(stays)]


def test_render_deletes_the_pages_that_left(project, capsys, monkeypatch):
    """The page of a card that left, a `.partial` a write left, and a leftover whose name differs only in case, which
    goes before the page is written: on a disk that does not tell them apart, the page would keep the leftover's name."""
    (project / "cards" / "B3.toml").unlink()
    put(project, "pages/cards/B2.md.partial", "half\n")
    put(project, "pages/roadmap/Base.md", "old\n")
    calls, write, delete = [], ops.write, ops.delete
    monkeypatch.setattr(ops, "write", lambda path, text: (calls.append(("write", path.name)), write(path, text)))
    monkeypatch.setattr(ops, "delete", lambda path: (calls.append(("delete", path.name)), delete(path)))
    assert ask(project, capsys, "render")[0] == 0
    names = {p.name for p in (project / "pages").rglob("*")}
    assert "B3.md" not in names and "B2.md.partial" not in names and "Base.md" not in names and "base.md" in names
    assert calls.index(("delete", "Base.md")) < calls.index(("write", "base.md"))


def test_a_render_killed_leaves_each_page_whole(project, capsys, monkeypatch):
    swap(project, "roadmap/base.toml", "Search by title and by author", "Search by title")
    old = {p: p.read_text(encoding="utf-8") for p in (project / "pages").rglob("*.md")}
    written, write = [], ops.write

    def dying(path, text):
        if written:
            raise RuntimeError("killed")
        written.append(path)
        write(path, text)
    monkeypatch.setattr(ops, "write", dying)
    with pytest.raises(RuntimeError):
        ask(project, capsys, "render")
    pages = build(store.Roadmap(project))
    for path, text in old.items():
        now = path.read_text(encoding="utf-8")
        assert now == text or now == "".join(p if isinstance(p, str) else p.markdown()
                                               for p in pages[path.relative_to(project).as_posix()]), path


@pytest.mark.parametrize("old, new, code", [
    ('file = "base"', 'file = ".base"', "out-of-form"), ('file = "base"', 'file = "Base"', "out-of-form"),
    ('file = "base"', 'file = "fam\u00edlia"', "out-of-form"), ('file = "delivery"', 'file = "base"', "family-twice"),
])
def test_a_family_file_is_lowercase_and_one_of_a_kind(project, capsys, old, new, code):
    """A page's name is the family's `file`: one that starts with a dot would be hidden, and one that a disk could take
    for another only by its case or its accents would be kept under the old name by git (P33)."""
    swap(project, "roadmap/map.toml", old, new)
    assert code in [f.code for f in ops.check(project)[1]]


def test_a_repository_that_starts_with_a_dot_is_a_name(project, capsys):
    swap(project, "cards/B2.toml", 'repos = ["shelf"]', 'repos = ["shelf", ".github"]')
    assert all(f.code != "out-of-form" for f in ops.check(project)[1])


def test_hard_links_at_the_partials_leave_the_outside_whole(project, capsys, tmp_path):
    outside = tmp_path / "outside.md"
    outside.write_text("someone else's\n", encoding="utf-8")
    prove(project, "B3", 1)
    os.link(outside, project / "pages" / "cards" / "B2.md.partial")
    os.link(outside, project / "state" / "B3.toml.partial")
    assert ask(project, capsys, "render")[0] == 0 and ask(project, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    assert outside.read_text(encoding="utf-8") == "someone else's\n"


def test_a_root_under_a_link_and_a_loop_in_the_pages(project, capsys, tmp_path):
    (project / "pages" / "loop").symlink_to(project, target_is_directory=True)
    (tmp_path / "via").symlink_to(project, target_is_directory=True)
    for root in (project, tmp_path / "via"):
        assert ask(root, capsys, "render")[0] == 0 and ask(root, capsys, "check")[0] == 0
    assert (project / "pages" / "loop").is_symlink()


def test_a_leftover_in_another_case_leaves_its_name_on_a_disk_that_does_not_tell(project, capsys, tmp_path):
    (tmp_path / "Probe").write_text("", encoding="utf-8")
    if not (tmp_path / "probe").exists():
        pytest.skip("this disk tells `Base.md` from `base.md`")
    (project / "pages" / "roadmap" / "base.md").unlink()
    put(project, "pages/roadmap/Base.md", "old\n")
    assert ask(project, capsys, "render")[0] == 0
    assert "base.md" in os.listdir(project / "pages" / "roadmap") and "Base.md" not in os.listdir(project / "pages" / "roadmap")


@pytest.mark.parametrize("given, planted", [("src", "src/books/api.py"), ("docs", "docs/architecture.md")])
def test_render_leaves_what_a_folder_given_for_the_pages_held(project, capsys, given, planted):
    """With the pages given a folder that holds other files, `render` writes among them and leaves them, and `check`
    names each, as it names any file in the pages' folder that is no page."""
    put(project, "notch.toml", f'[paths]\npages = "{given}"\n')
    before = (project / planted).read_bytes()
    assert ask(project, capsys, "render")[0] == 0 and (project / planted).read_bytes() == before
    code, out = ask(project, capsys, "check")
    assert code == 1 and f"{planted}: is no page: `render` keeps it" in out, out


@pytest.mark.parametrize("settings, link, moved, said", [
    ('[paths]\npages = "site/plan"\n', "site", None, ("path-link", "site", ("stands in the way", "site"))),
    ('[paths]\nstate = "data/state"\n', "data", "state", ("folder-unreadable", "data/state", ("not in shape",)))])
def test_a_link_in_a_folder_given_is_in_the_way(project, capsys, tmp_path, settings, link, moved, said):
    outside = tmp_path / "outside"
    outside.mkdir()
    if moved:
        (project / moved).rename(outside / moved)
    (project / link).symlink_to(outside, target_is_directory=True)
    put(project, "notch.toml", settings)
    prove(project, "B3", 1)
    beyond = sorted(p.relative_to(outside).as_posix() for p in outside.rglob("*"))
    assert said[:2] in [(f.code, f.file) for f in ops.check(project)[1]]
    for args in WRITES:
        code, out = ask(project, capsys, *args)
        assert code == 2 and all(term in out for term in said[2]), (args, out)
    assert sorted(p.relative_to(outside).as_posix() for p in outside.rglob("*")) == beyond
