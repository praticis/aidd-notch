"""A link that reaches the project's root by another name of the same folder reads as one inside it, and what resolves
outside is still refused: the disk's identity of a folder is asked only when the name fails, and not of a disk that
gives a folder no identity of its own."""

import errno
import os
import shutil
import subprocess
import sys

import pytest
from conftest import ask
from test_root import CANARY, found, linked, links

from aidd_notch.inside import GITS, OUTSIDE

READY = "mounts-ready-7c1d"
# Deeper than the interpreter lets a function call itself.
DEEP = pytest.mark.skipif(sys.platform == "darwin", reason="a link there says 1023 letters at most")


@pytest.fixture
def renamed(project, tmp_path, monkeypatch):
    """The root given by its own name, and every path inside it resolving under a second name of its folder, one neither
    `realpath` nor `readlink` sees through, as a bind mount, or another case on a disk that ignores case."""
    alias = tmp_path / "alias"
    real, root = os.path.realpath, os.path.realpath(project)

    def seeing(path, *args, **kwargs):
        where = real(path, *args, **kwargs)
        if os.fspath(path) == str(project) or not (where == root or where.startswith(root + os.sep)):
            return where
        return str(alias) + where[len(root):]

    mounted(monkeypatch, project, alias)
    monkeypatch.setattr(os.path, "realpath", seeing)
    return alias


def mounted(monkeypatch, folder, alias):
    """A link to a folder that the disk says is the folder, and no link, as a mount of it there."""
    os.symlink(folder, alias)
    told_the_root(monkeypatch, folder, alias)
    real = os.readlink

    def pointed(path, *args, **kwargs):
        if str(path) == str(alias):
            raise OSError(errno.EINVAL, os.strerror(errno.EINVAL), path)
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "readlink", pointed)


def told_the_root(monkeypatch, project, other):
    """The disk gives another path the identity of the root, as it does to a second name of one folder."""
    real, root = os.lstat, os.path.realpath(project)
    monkeypatch.setattr(os, "lstat", lambda path, *a, **k: real(root if str(path) == str(other) else path, *a, **k))


def proof_at(project, target):
    os.replace(project / "src" / "books" / "model.py", project / "src" / "books" / "real.py")
    linked(project, "src/books/model.py", target)


def reasons(findings):
    return {(f["code"], f["params"].get("detail")) for f in findings}


@links
def test_the_root_known_by_another_name_reads_inside_it(project, capsys, renamed):
    assert found(project, capsys) == []


@links
def test_a_link_by_another_name_of_the_root_reads_inside_it(project, capsys, renamed):
    proof_at(project, renamed / "src" / "books" / "real.py")
    assert found(project, capsys) == []


@links
def test_git_s_own_folder_by_another_name_of_the_root_is_refused(project, capsys, renamed):
    (project / ".git").mkdir()
    (project / ".git" / "model.py").write_text("class Book:\n    pass\n", encoding="utf-8")
    proof_at(project, project / ".git" / "model.py")
    assert ("proof-unreadable", GITS) in reasons(found(project, capsys))


@links
@pytest.mark.parametrize("name", ["GIT~1", ".git.", ".git ", ".GIT"])
def test_git_s_own_folder_by_a_name_an_ntfs_disk_gives_it_is_refused(project, capsys, name):
    """`GIT~1` is the short name such a disk also gives `.git`, which `realpath` keeps where it is mounted on Linux."""
    (project / name).mkdir(exist_ok=True)
    (project / name / "model.py").write_text("class Book:\n    pass\n", encoding="utf-8")
    proof_at(project, project / name / "model.py")
    assert ("proof-unreadable", GITS) in reasons(found(project, capsys))


@links
def test_what_lies_outside_stays_outside_when_the_root_has_another_name(project, capsys, renamed, tmp_path):
    (tmp_path / "out.py").write_text(f"class Book:\n    {CANARY} = 1\n", encoding="utf-8")
    proof_at(project, tmp_path / "out.py")
    findings = found(project, capsys)
    assert ("proof-unreadable", OUTSIDE) in reasons(findings) and CANARY not in str(findings)


@links
@pytest.mark.parametrize("name", ["src/books/gone.py", pytest.param("a/" * 1200 + "gone.py", id="deep", marks=DEEP)])
def test_a_file_missing_under_another_name_of_the_root_is_missing(project, capsys, renamed, name):
    proof_at(project, renamed / name)
    assert ("proof-missing", None) in reasons(found(project, capsys))


@links
@pytest.mark.parametrize("name", ["sub/secret.py", "sub/absent.py", "sub/secret.py/x", "sub/none/x",
                                  "src/books/real.py", pytest.param("sub/" + "a/" * 1200 + "x", id="deep", marks=DEEP)])
def test_a_mount_under_the_other_name_only_is_outside_whatever_it_holds(project, capsys, tmp_path, monkeypatch, name):
    """A folder the disk calls the root, whose files are not the root's under its own name, as a mount there only: what
    lies there, or does not, one of the root's own hidden included, is outside, and the answer is the same."""
    alias = tmp_path / "alias"
    (alias / "sub").mkdir(parents=True)
    (alias / "sub" / "secret.py").write_text(f"class Book:\n    {CANARY} = 1\n", encoding="utf-8")
    proof_at(project, alias / name)
    told_the_root(monkeypatch, project, os.path.realpath(alias))
    findings = found(project, capsys)
    assert ("proof-unreadable", OUTSIDE) in reasons(findings) and CANARY not in str(findings)


@links
def test_a_mount_under_the_other_name_where_the_root_has_a_link_is_outside(project, capsys, tmp_path, monkeypatch):
    """One file by both names, by the root's own through a link out of it: a hard link stands for a mount of the file."""
    alias, outside = tmp_path / "alias", tmp_path / "outside"
    (alias / "sub").mkdir(parents=True)
    outside.mkdir()
    (outside / "secret.py").write_text(f"class Book:\n    {CANARY} = 1\n", encoding="utf-8")
    os.link(outside / "secret.py", alias / "sub" / "secret.py")
    linked(project, "sub", outside)
    proof_at(project, alias / "sub" / "secret.py")
    told_the_root(monkeypatch, project, os.path.realpath(alias))
    findings = found(project, capsys)
    assert ("proof-unreadable", OUTSIDE) in reasons(findings) and CANARY not in str(findings)


@links
def test_a_folder_of_another_disk_with_the_number_of_the_root_is_outside(project, capsys, tmp_path, monkeypatch):
    alias = tmp_path / "alias"
    alias.mkdir()
    proof_at(project, alias / "gone.py")
    real, root, other = os.lstat, os.path.realpath(project), os.path.realpath(alias)

    def numbered(path, *args, **kwargs):
        if str(path) != other:
            return real(path, *args, **kwargs)
        mark = real(root)
        return os.stat_result((*mark[:2], mark.st_dev + 1, *mark[3:10]))

    monkeypatch.setattr(os, "lstat", numbered)
    assert ("proof-unreadable", OUTSIDE) in reasons(found(project, capsys))


@links
def test_a_folder_that_is_the_root_by_another_name_reads_as_by_its_own(project, capsys, tmp_path, monkeypatch):
    """`cards` a link to the root, which holds the cards: read by the root's other name as by its own."""
    for card in (project / "cards").glob("*.toml"):
        os.replace(card, project / card.name)
    linked(project, "cards", project)
    by_name = found(project, capsys)
    assert by_name == []
    alias, real, root = tmp_path / "alias", os.path.realpath, os.path.realpath(project)
    os.symlink(project, alias)
    told_the_root(monkeypatch, project, alias)
    monkeypatch.setattr(os.path, "realpath", lambda path, *a, **k: str(alias) if real(path, *a, **k) == root
                        and os.fspath(path) != str(project) else real(path, *a, **k))
    assert found(project, capsys) == by_name
    assert ask(project, capsys, "render")[0] == 0


@links
@pytest.mark.parametrize("ino, parent, why", [(0, "its own", OUTSIDE), (7, "the same", OUTSIDE), (7, "its own", None)])
def test_a_disk_that_gives_no_folder_its_own_identity_reads_nothing_outside(project, capsys, tmp_path, monkeypatch, ino,
                                                                           parent, why):
    """A number 0 for every file, the root's parent known apart (the root a mount point), or one number for every file,
    the parent's too or not: a folder outside the root would then be the root itself, and nothing of it is read."""
    (tmp_path / "out.py").write_text(f"class Book:\n    {CANARY} = 1\n", encoding="utf-8")
    proof_at(project, tmp_path / "out.py")
    real, above = os.lstat, os.path.realpath(project.parent)

    def blurred(path, *args, **kwargs):
        mark = real(path, *args, **kwargs)
        return mark if parent == "its own" and str(path) == above else os.stat_result((mark[0], ino, *mark[2:10]))

    monkeypatch.setattr(os, "lstat", blurred)
    findings = found(project, capsys)
    said = reasons(findings)
    assert ("proof-without-term", None) in said and CANARY not in str(findings), findings
    assert why is None or ("proof-unreadable", why) in said, findings


def in_a_namespace(script, *args):
    """What the tool says in a child that mounts as the script says, in a namespace of mounts of its own: as root, or
    as a user in a namespace of users; where the system lets neither, nothing to run, and why."""
    if not shutil.which("unshare"):
        pytest.skip("no `unshare`")
    for flags in (["--mount"], ["--mount", "--map-root-user"]):
        done = subprocess.run(["unshare", *flags, "sh", "-c",
                               f'{script} && echo {READY} >&2 && exec "$3" -m aidd_notch --root "$1" check',
                               "sh", *map(str, args), sys.executable], capture_output=True, text=True, check=False,
                              timeout=120)
        if READY in done.stderr:
            return done
    pytest.skip(f"no namespace of mounts here: {done.stderr.strip()}")


@links
def test_a_link_by_a_second_name_a_bind_mount_gives_reads(project, tmp_path):
    alias = tmp_path / "alias"
    alias.mkdir()
    proof_at(project, alias / "src" / "books" / "real.py")
    done = in_a_namespace('mount --bind "$1" "$2"', project, alias)
    assert done.returncode == 0 and done.stdout.strip().endswith("No finding."), done.stdout + done.stderr


@links
def test_a_loop_by_a_second_name_a_bind_mount_gives_is_one_of_the_root(project, tmp_path):
    alias = tmp_path / "alias"
    alias.mkdir()
    proof_at(project, alias / "src" / "books" / "model.py")
    done = in_a_namespace('mount --bind "$1" "$2"', project, alias)
    assert done.returncode == 1 and os.strerror(errno.ELOOP) in done.stdout, done.stdout + done.stderr


@links
def test_a_loop_by_a_second_name_of_the_root_is_one_of_the_root(project, capsys, renamed):
    proof_at(project, renamed / "src" / "books" / "model.py")
    assert ("proof-unreadable", os.strerror(errno.ELOOP)) in reasons(found(project, capsys))


@links
def test_a_loop_by_a_second_name_of_a_folder_above_the_root_is_one_of_the_root(project, capsys, tmp_path, monkeypatch):
    """As one written in another case, on a disk that ignores it."""
    mounted(monkeypatch, project.parent, tmp_path / "alias")
    proof_at(project, tmp_path / "alias" / project.name / "src" / "books" / "model.py")
    assert ("proof-unreadable", os.strerror(errno.ELOOP)) in reasons(found(project, capsys))


@links
def test_a_folder_above_the_root_that_cannot_be_asked_of_is_no_other_name(project, capsys, tmp_path, monkeypatch):
    real, above = os.lstat, os.path.realpath(project.parent)

    def told(path, *args, **kwargs):
        if str(path) == above:
            raise PermissionError(errno.EACCES, os.strerror(errno.EACCES), path)
        return real(path, *args, **kwargs)

    (tmp_path / "outside").mkdir()
    proof_at(project, tmp_path / "outside" / "gone.py")
    monkeypatch.setattr(os, "lstat", told)
    assert ("proof-unreadable", OUTSIDE) in reasons(found(project, capsys))


@links
def test_a_mount_under_a_bind_mount_only_is_outside(project, tmp_path):
    alias = tmp_path / "alias"
    alias.mkdir()
    (project / "sub").mkdir()
    proof_at(project, alias / "sub" / "secret.py")
    script = (f'mount --bind "$1" "$2" && mount -t tmpfs tmpfs "$2/sub"'
              f' && echo "class Book: {CANARY}" > "$2/sub/secret.py"')
    done = in_a_namespace(script, project, alias)
    assert done.returncode == 1 and OUTSIDE in done.stdout and CANARY not in done.stdout, done.stdout + done.stderr


@links
def test_a_link_in_another_case_reads_on_a_disk_that_ignores_case(project, capsys):
    upper = str(project.parent / project.name.swapcase())
    try:
        same = os.path.samestat(os.stat(project), os.stat(upper))
    except OSError:
        same = False
    if not same:
        pytest.skip("the disk tells case: give one that does not by `--basetemp`")
    proof_at(project, upper + "/src/books/real.py")
    assert found(project, capsys) == []
