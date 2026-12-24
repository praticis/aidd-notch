"""The links of a path, followed one by one: a loop reads nothing, whatever `realpath` makes of what comes after it, and
soon, however deep its links go; a path refused says one thing whatever lies outside the root, or in `.git`, on its way;
a chain that ends in the root reads however long it is; and the folder listed is the one that was checked."""

import errno
import os
import shutil
import threading
import tracemalloc
from pathlib import Path

import pytest
from conftest import ASCII, ask, put, said_in, swap
from test_root import CANARY, found, linked, links, shown
from test_root_names import proof_at, reasons

from aidd_notch.inside import GITS, OUTSIDE
from aidd_notch.store import resolved

LOOP = os.strerror(errno.ELOOP)
LINKS = 100


def in_time(call):
    """What a call gives, in a thread, so that one that hangs fails, and does not hang the tests."""
    said = []

    def run():
        try:
            said.append((call(), None))
        except BaseException as error:
            said.append((None, error))

    thread = threading.Thread(target=run, daemon=True)
    thread.start()
    thread.join(120)
    assert said, "it hangs"
    if said[0][1]:
        raise said[0][1]
    return said[0][0]


@links
@pytest.mark.parametrize("target", ["model.py/../out/secret.py", "gone/../again.py", "model.py/../../../git/secret.py"])
def test_a_loop_before_two_dots_reads_nothing(project, capsys, tmp_path, target):
    """`realpath` stops at the loop and drops it with the `..`: the link after it was never followed."""
    for folder in (tmp_path / "outside", project / ".git"):
        put(folder, "secret.py", f"class Book:\n    {CANARY} = 1\n")
    linked(project, "src/books/out", tmp_path / "outside")
    linked(project, "git", ".git")
    linked(project, "src/books/again.py", "again.py/../out/secret.py")
    proof_at(project, target)
    findings = found(project, capsys)
    assert {("proof-unreadable", LOOP), ("proof-without-term", None)} <= reasons(findings), findings


@links
@pytest.mark.parametrize("target, code, why", [
    ("gone/../real.py", "proof-missing", None), ("gone/a/../../real.py", "proof-missing", None),
    *((target, "proof-unreadable", os.strerror(errno.ENOTDIR)) for target in (
        "real.py/../real.py", "real.py/x/../../real.py", "real.py/../gone/../real.py")),
    ("gone/../../../../out/../{root}/src/books/real.py", "proof-unreadable", OUTSIDE)])
def test_a_step_up_from_what_is_no_folder_reads_nothing(project, capsys, target, code, why):
    """The text of the link names a file that is there, and the system opens nothing by it."""
    proof_at(project, target.format(root=project.name))
    assert not os.path.exists(project / "src" / "books" / "model.py")
    assert reasons(found(project, capsys)) == {(code, why), ("proof-without-term", None)}


@links
@pytest.mark.parametrize("beside", ["out", "{root}-old"], ids=["another name", "a name that begins with the root's"])
@pytest.mark.parametrize("there", ["nothing", "a file", "a folder"])
def test_a_way_out_and_back_answers_the_same_whatever_it_steps_up_from_outside(project, capsys, tmp_path, there, beside):
    beside = beside.format(root=project.name)
    if there == "a file":
        (tmp_path / beside).write_text(CANARY, encoding="utf-8")
    elif there == "a folder":
        (tmp_path / beside).mkdir()
    proof_at(project, f"../../../{beside}/../{project.name}/src/books/real.py")
    assert found(project, capsys) == []


@links
@pytest.mark.parametrize("folder", ["roadmap", "cards", "state", "pages"])
def test_a_folder_by_a_loop_before_two_dots_is_not_listed(project, capsys, tmp_path, folder):
    shutil.copytree(project / folder, tmp_path / "outside")
    for name in (f"{CANARY}.toml", f"{CANARY}.md"):
        put(tmp_path / "outside", name, f'{CANARY} = "{CANARY}"\n')
    base = tmp_path / "outside" / "base.toml"
    if base.exists():
        base.write_text(base.read_text(encoding="utf-8").replace("The catalog of books", CANARY), encoding="utf-8")
    linked(project, "out", tmp_path / "outside")
    linked(project, folder, f"{folder}/../out")
    said = [ask(project, capsys, *args) for args in (("check",), ("check", "--json"), ("status",), ("render",))]
    assert all(code in (0, 1, 2) for code, _ in said) and not any(CANARY in out for _, out in said), said
    assert not any(CANARY in text for text in shown(project))


OUT_AND_BACK = "../../../outside/q/../../{root}/src/books/model.py"
GIT_AND_BACK = "../../.git/q/../../src/books/model.py"
KINDS = ("nothing", "a file", "a folder", "a link")


@links
@pytest.mark.parametrize("way, why, there", [
    *((OUT_AND_BACK, OUTSIDE, there) for there in KINDS), *((GIT_AND_BACK, GITS, there) for there in KINDS),
    *(("../../.git/x/../../../outside/q", GITS, there) for there in KINDS),
    *(("../../../outside/x/../../{root}/.git/q", OUTSIDE, there) for there in KINDS)])
def test_what_is_refused_says_one_thing_whatever_lies_on_its_way(project, capsys, tmp_path, way, why, there):
    """The reason of the first step out: the ones after it are what a link there makes them."""
    for folder in (tmp_path / "outside", project / ".git"):
        folder.mkdir()
        if there == "a file":
            (folder / "q").write_text(CANARY, encoding="utf-8")
        elif there == "a folder":
            (folder / "q").mkdir()
        elif there == "a link":
            os.symlink(project / "src" / "books" / "model.py", folder / "q")
        if there != "nothing":
            (folder / "x").mkdir()
    proof_at(project, way.format(root=project.name))
    assert ("proof-unreadable", why) in reasons(found(project, capsys))


@links
@pytest.mark.parametrize("to, why", [("outside", OUTSIDE), ("a-longer-name-outside", OUTSIDE), (".", OUTSIDE),
                                     ("shelf/.git", GITS)])
def test_a_path_the_locale_cannot_write_says_nothing_of_what_lies_outside(project, tmp_path, to, why):
    """Python's own reason counts the letters up to the name it cannot write, the ones outside included."""
    for folder in ("outside", "shelf/.git"):
        (tmp_path / folder).mkdir()
    linked(project, "src/out", tmp_path / to)
    swap(project, "cards/B2.toml", "src/books/model.py", "src/out/\\u043a.py")
    code, out, err = said_in(project, ASCII, "check")
    assert code == 1 and not err and why.encode() in out and b"codec" not in out, (code, out, err)


@links
def test_a_loop_by_a_link_outside_is_outside_after_links_walked_twice(project, capsys, tmp_path):
    """Each link walks the one before twice: a walk that forgets where one ends takes it for a loop, or never ends."""
    books = project / "src" / "books"
    (books / "d").mkdir()
    for n in range(60):
        os.symlink(f"n{n - 1}/../n{n - 1}" if n else "d", books / f"n{n}")
    for name, onto in ((books / "back.py", tmp_path / "out.py"), (tmp_path / "out.py", books / "again.py"),
                       (books / "again.py", books / "back.py")):
        os.symlink(onto, name)
    proof_at(project, "n59/../back.py")
    assert ("proof-unreadable", OUTSIDE) in reasons(in_time(lambda: found(project, capsys)))


@links
@pytest.mark.parametrize("before", ["", "/"])
@pytest.mark.parametrize("name, why", [("src/books/model.py", LOOP), (".git/config", GITS)])
def test_a_way_by_an_absolute_name_of_the_root_is_one_of_the_root(project, capsys, before, name, why):
    """The folders above the root are no step out of it, by another name of theirs too, as `//tmp` is one of `/tmp`."""
    proof_at(project, f"{before}{project}/{name}")
    assert ("proof-unreadable", why) in reasons(found(project, capsys))


@links
@pytest.mark.parametrize("length", [60, 1100])
def test_a_long_chain_that_ends_in_the_root_reads(project, capsys, length):
    for n in range(length):
        os.symlink(f"c{n + 1}" if n + 1 < length else "real.py", project / "src" / "books" / f"c{n}")
    proof_at(project, "c0")
    assert found(project, capsys) == []


@links
def test_a_link_to_nothing_by_two_slashes_is_in_the_root_of_the_disk(tmp_path):
    os.symlink(f"/{tmp_path}/gone", tmp_path / "dead")
    where, why = resolved(Path("/"), f"{tmp_path}/dead"[1:])
    assert (where, why) == (os.path.realpath(tmp_path / "gone"), None)


@pytest.mark.parametrize("error, why", [(FileNotFoundError(), None), (PermissionError(errno.EACCES, "shut"), "shut"),
                                        (RecursionError(), LOOP)])
def test_a_root_that_does_not_resolve_is_a_reason_and_no_failure(monkeypatch, error, why):
    """As one given by its name from a folder deleted since, by another's `/proc`, or by a chain of a thousand links."""
    def failing(path, *args, **kwargs):
        raise error

    monkeypatch.setattr(os.path, "realpath", failing)
    assert resolved(Path("."), "notch.toml") == (None, why)


@links
def test_a_loop_of_deep_links_ends_soon(project, capsys):
    """Each link goes 200 folders down and up again: a step that costs what every one before it did takes minutes."""
    for n in range(LINKS):
        os.symlink("a/" * 200 + "../" * 200 + f"c{(n + 1) % LINKS}", project / "src" / "books" / f"c{n}")
    proof_at(project, "c0")
    assert ("proof-unreadable", LOOP) in reasons(in_time(lambda: found(project, capsys)))


def asking(monkeypatch):
    """Each path the disk is asked of from now on, as often as it is."""
    asked = []
    for name in ("lstat", "readlink"):
        def told(path, *args, real=getattr(os, name), **kwargs):
            asked.append(path)
            return real(path, *args, **kwargs)

        monkeypatch.setattr(os, name, told)
    return asked


@links
def test_a_step_is_asked_of_the_disk_once_and_the_way_back_never(project, monkeypatch):
    """A loop of links, each going 40 times into a folder that is not there and back."""
    for n in range(10):
        os.symlink("a/../" * 40 + f"c{(n + 1) % 10}", project / f"c{n}")
    asked = asking(monkeypatch)
    assert resolved(project, "c0") == (None, LOOP)
    assert len(asked) < 10 * 60 + 2 * len(project.parts), len(asked)


@links
def test_the_disk_is_asked_of_each_folder_above_the_root_once(project, monkeypatch):
    """A loop of absolute links, each going 40 times by the first folder above the root: some questions a step."""
    first = project.parts[1]
    for n in range(10):
        os.symlink(f"/{first}/.." * 40 + f"{project}/c{(n + 1) % 10}", project / f"c{n}")
    asked = asking(monkeypatch)
    assert resolved(project, "c0") == (None, LOOP)
    # Each folder above the root is also told once from each of the others.
    assert len(asked) < 10 * 80 * 4 + 4 * len(project.parts) ** 2, len(asked)


@links
def test_a_path_longer_than_the_system_takes_is_the_last_step_asked_of(project, monkeypatch):
    """Of a chain that goes 5000 folders down, two letters each, in a path of 4096 at most."""
    for n in range(10):
        os.symlink((f"c{n + 1}" if n < 9 else "gone") + "/a" * 500, project / f"c{n}")
    asked = asking(monkeypatch)
    assert resolved(project, "c0") == (None, os.strerror(errno.ENAMETOOLONG))
    assert len(asked) < 4096, len(asked)


@links
@pytest.mark.parametrize("end, why", [("real.py", os.strerror(errno.ENAMETOOLONG)), ("../../../outside", OUTSIDE)])
def test_a_chain_of_deep_links_takes_little_memory(project, capsys, end, why):
    """Each link goes 500 folders down from the next: past the longest path the system takes, nothing opens."""
    for n in range(LINKS):
        os.symlink((f"c{n + 1}" if n + 1 < LINKS else end) + "/a" * 500, project / "src" / "books" / f"c{n}")
    proof_at(project, "c0")
    tracemalloc.start()
    try:
        said = reasons(in_time(lambda: found(project, capsys)))
        peak = tracemalloc.get_traced_memory()[1]
    finally:
        tracemalloc.stop()
    assert ("proof-unreadable", why) in said and peak < 64 * 2**20, (said, peak)


@links
@pytest.mark.parametrize("rel, code", [("pages", "pages-folder-unreadable"),
                                       ("pages/cards/B9.md", "pages-entry-unreadable")])
def test_a_loop_in_the_pages_is_said_in_its_place(project, capsys, rel, code):
    linked(project, rel, rel.split("/")[-1])
    findings = found(project, capsys)
    assert any((f["code"], f["file"], f["params"].get("detail")) == (code, rel, LOOP) for f in findings), findings


@links
def test_the_pages_folder_out_of_the_root_is_said_once(project, capsys, tmp_path):
    """As a link in a write's way, by `check` and by the refusal of `render`, and not again as a folder not listed."""
    shutil.copytree(project / "pages", tmp_path / "outside")
    linked(project, "pages", tmp_path / "outside")
    findings = found(project, capsys)
    assert [(f["code"], f["file"]) for f in findings if f["code"] != "page-stale"] == [("path-link", "pages")], findings
    code, said = ask(project, capsys, "render")
    assert code == 2 and OUTSIDE not in said, said


@links
@pytest.mark.parametrize("rel, partial", [("pages", "ROADMAP.md.partial"), ("pages/cards", "B1.md.partial")])
def test_a_partial_copy_past_a_link_out_of_the_root_does_not_change_the_answer(project, capsys, tmp_path, rel, partial):
    shutil.copytree(project / rel, tmp_path / "outside")
    linked(project, rel, tmp_path / "outside")
    said = [ask(project, capsys, command) for command in ("check", "render")]
    (tmp_path / "outside" / partial).mkdir()
    assert [ask(project, capsys, command) for command in ("check", "render")] == said


def test_a_partial_copy_beside_a_page_that_is_in_the_way_is_said_too(project, capsys):
    for name in ("ROADMAP.md", "ROADMAP.md.partial"):
        (project / "pages" / name).unlink(missing_ok=True)
        (project / "pages" / name).mkdir()
    said = {(f["code"], f["file"]) for f in found(project, capsys)}
    assert {("path-folder", "pages/ROADMAP.md"), ("partial-in-the-way", "pages/ROADMAP.md.partial")} <= said, said


@links
def test_a_link_outside_that_cannot_be_read_is_outside(project, capsys, tmp_path, monkeypatch):
    os.symlink("nowhere", tmp_path / "shut")
    proof_at(project, tmp_path / "shut" / "x.py")
    real = os.readlink

    def shut(path, *args, **kwargs):
        if str(path).endswith("shut"):
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), path)
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "readlink", shut)
    assert ("proof-unreadable", OUTSIDE) in reasons(found(project, capsys))


@links
@pytest.mark.parametrize("rel", ["roadmap", "cards", "state", "pages", "pages/cards"])
def test_a_folder_is_listed_where_it_was_checked(project, capsys, monkeypatch, rel):
    """Where the path resolved, no link left in it: the system may follow one, as those of `/proc`, elsewhere than its
    text says."""
    os.replace(project / rel, project / "kept")
    linked(project, rel, project / "kept")
    asked, scan = [], os.scandir
    monkeypatch.setattr(os, "scandir", lambda path=".": asked.append(path) or scan(path))
    for args in (("check",), ("render",), ("status",), ("marks",)):
        ask(project, capsys, *args)
    monkeypatch.undo()
    assert asked and [path for path in map(str, asked) if path != os.path.realpath(path)] == []
