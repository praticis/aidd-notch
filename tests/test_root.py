"""Nothing read outside the project's root: a path a card gives is one of the project, and no file or folder is read or
listed where it resolves outside the root or into `.git`, nor anything of it shown; a link that stays in the root reads
as before."""

import errno
import json
import os
import shutil
import threading

import pytest
from conftest import ask, git, notch, put
from test_notch_routes import grown_by, regrown, ticked

from aidd_notch import cli
from aidd_notch.inside import GITS, OUTSIDE

CANARY = "CANARY-5e3f"
links = pytest.mark.skipif(not hasattr(os, "symlink"), reason="no `os.symlink`")


@pytest.fixture
def outside(tmp_path):
    there = tmp_path / "outside"
    there.mkdir()
    return there


def proving(project, path, term="class Book"):
    card = project / "cards" / "B2.toml"
    text = card.read_text(encoding="utf-8")
    old = 'proof = ["src/books/model.py"]\nproof_has = ["class Book"]'
    assert text.count(old) == 1
    card.write_text(text.replace(old, f'proof = ["{path}"]\nproof_has = ["{term}"]'), encoding="utf-8")


def found(project, capsys):
    code, out = ask(project, capsys, "check", "--json")
    assert code in (0, 1), out
    return json.loads(out)["findings"]


def linked(project, rel, target):
    path = project / rel
    if path.is_dir() and not path.is_symlink():
        shutil.rmtree(path)
    elif os.path.lexists(path):
        path.unlink()
    path.parent.mkdir(parents=True, exist_ok=True)
    os.symlink(target, path)


@pytest.mark.parametrize("path", ["/etc/hostname", "../x", "a/../../x", "a/..", "..", ".git/config", "a/.git/b",
                                  ".GIT/config", ".git./config"])
def test_a_path_out_of_the_project_is_out_of_form(project, capsys, path):
    proving(project, path)
    assert any(f["code"] == "out-of-form" and f["params"]["text"] == path for f in found(project, capsys))


@pytest.mark.parametrize("path", ["./src/books/model.py", "src//books/model.py", "a..b", ".github/x", ".gitignore"])
def test_a_path_of_the_project_keeps_its_form(project, capsys, path):
    proving(project, path)
    assert not any(f["code"] == "out-of-form" for f in found(project, capsys))


# Each file and folder the tool reads or lists, swapped for a link to a copy outside the root that names the canary
# where a read would show it: in a key a shape finding names, in a title a page shows, in a file name a listing says.
TARGETS = ["notch.toml", "roadmap/base.toml", "cards/B2.toml", "state/B2.toml", "src/books/model.py",
           "docs/architecture.md", "pages/STANDING.md", "pages/cards/B2.md", "roadmap", "cards", "state", "pages",
           "pages/cards"]


def planted(project, outside, rel):
    there = outside / rel.replace("/", "_")
    placed = project / rel
    if placed.is_dir():
        shutil.copytree(placed, there)
        (there / f"{CANARY}.toml").write_text(f'{CANARY} = "{CANARY}"\n', encoding="utf-8")
        (there / f"{CANARY}.md").write_text(CANARY, encoding="utf-8")
    else:
        text = placed.read_text(encoding="utf-8") if placed.exists() else ""
        text = text.replace("The catalog of books", CANARY)
        there.write_text(text + (f'\n{CANARY} = "{CANARY}"\n' if rel.endswith(".toml") else f"\n{CANARY}\n"),
                         encoding="utf-8")
    linked(project, rel, there)


def shown(project):
    texts = []
    for top, folders, names in os.walk(project):
        folders[:] = [name for name in folders if not os.path.islink(os.path.join(top, name))]
        texts += [open(os.path.join(top, name), encoding="utf-8", errors="replace").read() for name in names
                  if not os.path.islink(os.path.join(top, name))]
    return texts


@links
@pytest.mark.parametrize("rel", TARGETS)
def test_nothing_outside_the_root_is_read_or_shown(project, capsys, outside, rel):
    planted(project, outside, rel)
    said = [ask(project, capsys, *args) for args in (("check",), ("check", "--json"), ("marks",), ("status",),
                                                    ("render",), ("check",))]
    assert all(code in (0, 1, 2) for code, _ in said), said
    assert not any(CANARY in out for _, out in said), said
    assert not any(CANARY in text for text in shown(project))


@links
@pytest.mark.parametrize("rel", ["roadmap", "cards", "state", "pages", "pages/cards"])
def test_no_folder_outside_the_root_is_listed(project, capsys, outside, monkeypatch, rel):
    planted(project, outside, rel)
    listed, real = [], os.scandir

    def scanning(path="."):
        listed.append(os.path.realpath(path))
        return real(path)

    monkeypatch.setattr(os, "scandir", scanning)
    for args in (("check",), ("render",), ("status",), ("marks",)):
        ask(project, capsys, *args)
    monkeypatch.undo()
    assert not [path for path in listed if path.startswith(os.path.realpath(outside))], listed


@links
@pytest.mark.parametrize("rel, code", [("src/books/model.py", "proof-unreadable"),
                                       ("docs/architecture.md", "read-unreadable"),
                                       ("cards/B2.toml", "file-unreadable"), ("cards", "folder-unreadable")])
def test_what_resolves_outside_the_root_is_a_finding_that_says_so(project, capsys, outside, rel, code):
    planted(project, outside, rel)
    assert any(f["code"] == code and f["params"].get("detail") == OUTSIDE for f in found(project, capsys))


@links
def test_a_file_to_read_outside_the_root_has_no_mark(project, capsys, outside):
    planted(project, outside, "docs/architecture.md")
    code, out = ask(project, capsys, "marks")
    assert f"docs/architecture.md @ {OUTSIDE}" in out, out


@links
def test_a_proof_outside_the_root_is_no_oracle(project, capsys, outside):
    (outside / "model.py").write_text("class Book:\n    pass\n", encoding="utf-8")
    linked(project, "src/books/model.py", outside / "model.py")
    assert any(f["code"] == "proof-unreadable" and f["params"]["detail"] == OUTSIDE for f in found(project, capsys))


@links
@pytest.mark.skipif(not os.path.exists("/proc/self/environ"), reason="no `/proc`")
def test_the_environment_is_no_proof(project, capsys):
    linked(project, "src/books/model.py", "/proc/self/environ")
    assert any(f["code"] == "proof-unreadable" and f["params"]["detail"] == OUTSIDE for f in found(project, capsys))


@links
@pytest.mark.parametrize("folder", [".git", "sub/.git"])
def test_git_s_own_folder_is_not_read_through_a_link(project, capsys, folder):
    put(project, f"{folder}/config", f"[remote]\n\turl = https://user:{CANARY}@example.invalid/r\n")
    os.symlink(folder, project / "lnk")
    proving(project, "lnk/config", CANARY[:6])
    assert any(f["code"] == "proof-unreadable" and f["params"]["detail"] == GITS for f in found(project, capsys))


@links
@pytest.mark.parametrize("length", [1, 1100])
def test_a_loop_of_links_is_a_finding_and_no_traceback(project, capsys, length):
    names = [f"src/books/l{n}" for n in range(length)]
    for name, onto in zip(names, [*names[1:], names[0]]):
        os.symlink(os.path.basename(onto), project / name)
    proving(project, names[0])
    assert any(f["code"] == "proof-unreadable" and f["params"]["detail"] == os.strerror(errno.ELOOP)
               for f in found(project, capsys))


@links
@pytest.mark.skipif(not hasattr(os, "O_NOFOLLOW"), reason="no `O_NOFOLLOW`")
def test_a_link_put_at_a_file_after_it_was_checked_is_not_followed(project, capsys, outside, monkeypatch):
    (outside / "model.py").write_text(f"class Book:\n    {CANARY} = 1\n", encoding="utf-8")
    real, model = os.open, os.path.realpath(project / "src" / "books" / "model.py")

    def swapped(path, flags, *args):
        if str(path) == model and not os.path.islink(path):
            os.unlink(path)
            os.symlink(outside / "model.py", path)
        return real(path, flags, *args)

    monkeypatch.setattr(os, "open", swapped)
    findings = found(project, capsys)
    monkeypatch.undo()
    assert any(f["code"] == "proof-unreadable" and f["params"]["detail"] == os.strerror(errno.ELOOP)
               for f in findings), findings


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no `os.mkfifo`")
def test_a_fifo_put_at_a_file_after_it_was_checked_is_no_text(project, capsys, monkeypatch):
    real, model = os.open, os.path.realpath(project / "src" / "books" / "model.py")

    def swapped(path, flags, *args):
        if str(path) == model and os.path.isfile(path):
            os.unlink(path)
            os.mkfifo(path)
        return real(path, flags, *args)

    monkeypatch.setattr(os, "open", swapped)
    said = []
    worker = threading.Thread(target=lambda: said.append(found(project, capsys)), daemon=True)
    worker.start()
    worker.join(10)
    monkeypatch.undo()
    assert said and any(f["code"] == "proof-missing" for f in said[0]), said


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no `os.mkfifo`")
def test_a_fifo_reached_by_a_link_in_the_root_never_hangs(project, capsys):
    os.mkfifo(project / "src" / "books" / "pipe")
    linked(project, "src/books/model.py", "pipe")
    said = []
    worker = threading.Thread(target=lambda: said.append(found(project, capsys)), daemon=True)
    worker.start()
    worker.join(10)
    assert said and any(f["code"] == "proof-missing" for f in said[0]), said


@links
def test_a_link_that_stays_in_the_root_reads_as_before(project, capsys):
    put(project, "conf/notch.toml", '[labels]\nthe_families = "Inside families"\n')
    os.symlink("conf/notch.toml", project / "notch.toml")
    (project / "kept").mkdir()
    os.replace(project / "cards" / "B2.toml", project / "kept" / "B2.toml")
    os.symlink("../kept/B2.toml", project / "cards" / "B2.toml")
    os.replace(project / "src" / "books" / "model.py", project / "src" / "books" / "real.py")
    os.symlink("real.py", project / "src" / "books" / "model.py")
    assert ask(project, capsys, "render")[0] == 0
    assert ask(project, capsys, "check")[1].strip().endswith("No finding.")
    assert any("Inside families" in page.read_text(encoding="utf-8") for page in (project / "pages").rglob("*.md"))


@links
def test_a_link_that_cannot_be_read_is_a_finding_and_no_traceback(project, capsys, monkeypatch):
    (project / "kept").mkdir()
    os.replace(project / "cards" / "B2.toml", project / "kept" / "B2.toml")
    os.symlink("../kept/B2.toml", project / "cards" / "B2.toml")

    def broken(path, *args, **kwargs):
        raise OSError(errno.EIO, os.strerror(errno.EIO), path)

    monkeypatch.setattr(os, "readlink", broken)
    code, out = ask(project, capsys, "check", "--json")
    monkeypatch.undo()
    assert code == 1 and any(f["code"] == "file-unreadable" and f["params"]["detail"] == os.strerror(errno.EIO)
                             for f in json.loads(out)["findings"]), out


@links
def test_the_root_given_by_a_link_reads_inside_it(project, capsys, tmp_path):
    os.symlink(project, tmp_path / "by-a-link")
    code, out = ask(tmp_path / "by-a-link", capsys, "check")
    assert code == 0 and out.strip().endswith("No finding."), out


@links
def test_a_page_entry_that_leaves_the_root_is_refused(project, capsys, outside):
    (outside / "page.md").write_text(CANARY, encoding="utf-8")
    os.symlink(outside / "page.md", project / "pages" / "cards" / "B9.md")
    os.symlink(outside, project / "pages" / "cards" / "B8.md")
    os.symlink(outside / "page.md", project / "pages" / "notes.txt")
    findings = found(project, capsys)
    refused = {f["file"] for f in findings if f["code"] == "pages-entry-unreadable" and f["params"]["detail"] == OUTSIDE}
    assert refused == {"pages/cards/B9.md", "pages/cards/B8.md", "pages/notes.txt"}, findings
    code, out = ask(project, capsys, "render")
    assert code == 2 and CANARY not in out, out
    assert all(os.path.islink(project / rel) for rel in refused) and (outside / "page.md").read_text() == CANARY


@links
def test_an_entry_under_a_folder_already_in_the_way_is_said_once(project, capsys, outside):
    (outside / "y.md").write_text(CANARY, encoding="utf-8")
    os.symlink(outside / "y.md", project / "docs" / "y.md")
    linked(project, "pages/roadmap", "../docs")
    findings = found(project, capsys)
    assert ("path-link", "pages/roadmap") in {(f["code"], f["file"]) for f in findings}, findings
    assert not any(f["code"] == "pages-entry-unreadable" and f["file"].startswith("pages/roadmap/")
                   for f in findings), findings
    code, out = ask(project, capsys, "render")
    assert code == 2 and "pages/roadmap/y.md" not in out and CANARY not in out, out


@links
@pytest.mark.parametrize("rel", ["pages/cards/B9.md", "pages/cards", "cards/B2.toml", "src/books/model.py",
                                 "docs/architecture.md"])
def test_what_lies_outside_does_not_change_the_answer(project, capsys, tmp_path, rel):
    answers = []
    for kind in ("file", "folder", "nothing", "a link back", "the root", "a chain"):
        copy = shutil.copytree(project, tmp_path / kind, symlinks=True)
        target = tmp_path / f"out-{kind}"
        if kind == "file":
            target.write_text(f"{CANARY}\n", encoding="utf-8")
        elif kind == "folder":
            target.mkdir()
            (target / f"{CANARY}.md").write_text(CANARY, encoding="utf-8")
        elif kind == "a link back":
            os.symlink(copy / rel, target)
        elif kind == "the root":
            os.symlink(copy, target)
            target = target / rel
        for n in range(1100 if kind == "a chain" else 0):
            os.symlink(tmp_path / f"c{n + 1}", tmp_path / f"c{n}" if n else target)
        linked(copy, rel, target)
        answers.append(found(copy, capsys))
    assert all(answer == answers[0] for answer in answers), answers


@links
def test_watch_sees_no_folder_outside_the_root(project, outside):
    planted(project, outside, "cards")
    assert not any(rel.startswith("cards/") for rel in cli.stamp(project))


@links
def test_the_launcher_hashes_no_proof_outside_the_root(repo, outside):
    grown_by(repo, "src/books/guard.py")
    (repo / "src" / "books" / "guard.py").write_text("def guard():\n    pass\n", encoding="utf-8")
    ticked(repo, "B2:5")
    (outside / "guard.py").write_text("def guard():\n    pass\n", encoding="utf-8")
    linked(repo, "src/books/guard.py", outside / "guard.py")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "link it out")
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and OUTSIDE in done.stderr and "as the disk has it" not in done.stderr, done.stderr


@links
def test_a_page_entry_into_git_s_own_folder_is_refused(project, capsys):
    put(project, ".git/config", "[core]\n")
    os.symlink("../../.git/config", project / "pages" / "cards" / "B9.md")
    assert ("pages-entry-unreadable", "pages/cards/B9.md", GITS) in [
        (f["code"], f["file"], f["params"].get("detail")) for f in found(project, capsys)]
    assert ask(project, capsys, "render")[0] == 2 and os.path.islink(project / "pages" / "cards" / "B9.md")


@links
def test_a_folder_of_the_pages_out_of_the_root_stands_in_the_way_and_its_pages_are_stale(project, capsys, outside):
    planted(project, outside, "pages/cards")
    said = sorted((f["code"], f["file"], f["params"].get("detail")) for f in found(project, capsys))
    assert said == [*(("page-stale", f"pages/cards/{card}.md", None) for card in ("B1", "B2", "B3")),
                    ("path-link", "pages/cards", None)], said


@links
def test_watch_follows_no_file_out_of_the_root(project, outside):
    planted(project, outside, "cards/B2.toml")
    before = cli.stamp(project)
    os.utime(outside / "cards_B2.toml", ns=(10 ** 18, 10 ** 18))
    assert "cards/B2.toml" in before and cli.stamp(project) == before


@links
def test_the_launcher_reads_no_card_outside_the_root(repo, outside):
    regrown(repo)
    (outside / "B2.toml").write_text('repos = ["a", "b"]\n', encoding="utf-8")
    git(repo, "update-index", "--assume-unchanged", "cards/B2.toml")
    linked(repo, "cards/B2.toml", outside / "B2.toml")
    done = notch(repo, "close", "B2")
    assert done.returncode == 2 and OUTSIDE in done.stderr and "repositories" not in done.stderr, done.stderr
