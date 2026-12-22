"""The project's lock as a write takes and frees it: its line, written whole, and a write that frees only its own
and leaves none behind."""

import errno
import os
import socket
import threading
import time

import pytest
from conftest import ask, written

from aidd_notch import lock

LOCK = ".aidd-notch.lock"


def test_the_lock_names_the_process_and_its_host(project, monkeypatch):
    monkeypatch.setattr(socket, "gethostname", lambda: "somewhere")
    with lock.locked(project):
        line = (project / LOCK).read_text(encoding="utf-8")
    assert line.startswith(f"pid {os.getpid()} on somewhere, "), line


def test_a_lock_that_is_no_longer_ours_is_left_alone(project):
    first, second = lock.locked(project), lock.locked(project)
    first.__enter__()
    (project / LOCK).unlink()
    second.__enter__()
    line = (project / LOCK).read_text(encoding="utf-8")
    first.__exit__(None, None, None)
    assert (project / LOCK).read_text(encoding="utf-8") == line
    second.__exit__(None, None, None)
    assert not (project / LOCK).exists()


def test_a_lock_that_holds_our_line_and_more_is_not_ours(project):
    with lock.locked(project):
        line = (project / LOCK).read_bytes()
        (project / LOCK).write_bytes(line + b"more\n")
    assert (project / LOCK).exists()


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="no `os.symlink`")
def test_a_link_put_in_the_lock_during_a_write_is_not_read_nor_deleted(project, tmp_path):
    target = tmp_path / "target"
    with lock.locked(project):
        target.write_bytes((project / LOCK).read_bytes())
        (project / LOCK).unlink()
        os.symlink(target, project / LOCK)
    assert (project / LOCK).is_symlink() and target.exists()


def test_the_lock_on_the_disk_is_its_line_as_bytes(project, monkeypatch):
    monkeypatch.setattr(socket, "gethostname", lambda: "somewhere")
    monkeypatch.setattr(time, "strftime", lambda *args: "2026-12-02 10:00:00")
    monkeypatch.setattr(lock.secrets, "token_hex", lambda n: "0" * 2 * n)
    with lock.locked(project):
        line = (project / LOCK).read_bytes()
    assert line == f"pid {os.getpid()} on somewhere, 2026-12-02 10:00:00, {'0' * 16}\n".encode()


def test_a_short_write_is_finished(project, monkeypatch):
    real = os.write
    monkeypatch.setattr(os, "write", lambda fd, data: real(fd, data[: max(1, len(data) // 2)]))
    with lock.locked(project):
        line = (project / LOCK).read_bytes()
    monkeypatch.undo()
    assert line.startswith(b"pid ") and line.endswith(b"\n") and not (project / LOCK).exists()


@pytest.mark.parametrize("where", ["write", "close"])
def test_a_line_that_cannot_be_written_leaves_no_lock(project, capsys, monkeypatch, where):
    real, calls = getattr(os, where), []

    def failing(fd, *args):
        calls.append(fd)
        if where == "write" and len(calls) == 1:
            return real(fd, args[0][: len(args[0]) // 2])
        if where == "close":
            real(fd)
            if len(calls) > 1:
                return None
        raise OSError(errno.ENOSPC, "No space left on device")

    before = written(project)
    monkeypatch.setattr(os, where, failing)
    code, out = ask(project, capsys, "render")
    monkeypatch.undo()
    assert code == 2 and "cannot be taken: No space left on device" in out, out
    assert not (project / LOCK).exists() and written(project) == before


@pytest.mark.skipif(os.name == "nt", reason="a file open on Windows cannot be deleted")
def test_a_take_whose_line_fails_deletes_only_the_file_it_made(project, capsys, monkeypatch):
    def swapped(fd, data):
        (project / LOCK).unlink()
        (project / LOCK).write_bytes(b"theirs\n")
        raise OSError(errno.EIO, "Input/output error")

    monkeypatch.setattr(os, "write", swapped)
    code, out = ask(project, capsys, "render")
    monkeypatch.undo()
    assert code == 2 and "cannot be taken: Input/output error" in out, out
    assert (project / LOCK).read_bytes() == b"theirs\n"


def test_a_write_that_writes_nothing_is_refused(project, monkeypatch):
    monkeypatch.setattr(os, "write", lambda fd, data: 0)
    said = []

    def take():
        try:
            with lock.locked(project):
                said.append("taken")
        except lock.Refused as why:
            said.append(str(why))

    worker = threading.Thread(target=take, daemon=True)
    worker.start()
    worker.join(3)
    monkeypatch.undo()
    assert said and "cannot be taken" in said[0] and not (project / LOCK).exists(), said


def test_a_take_stopped_while_it_writes_its_line_leaves_no_lock(project, monkeypatch):
    def interrupted(fd, data):
        raise KeyboardInterrupt

    monkeypatch.setattr(os, "write", interrupted)
    with pytest.raises(KeyboardInterrupt):
        with lock.locked(project):
            pass
    monkeypatch.undo()
    assert not (project / LOCK).exists()


def test_an_unlink_a_reader_blocks_is_tried_again(project, monkeypatch):
    real, calls = os.unlink, []

    def busy(path, *args, **kwargs):
        calls.append(path)
        if len(calls) <= 2:
            raise PermissionError(errno.EACCES, "in use")
        return real(path, *args, **kwargs)

    with lock.locked(project):
        monkeypatch.setattr(os, "unlink", busy)
    monkeypatch.undo()
    assert len(calls) == 3 and not (project / LOCK).exists()


def test_a_release_that_stays_refused_gives_up_after_1_s(project, monkeypatch):
    clock, calls = [0.0], []

    def refused(path, *args, **kwargs):
        calls.append(path)
        if len(calls) > 200:
            raise RuntimeError("the release never gives up")
        raise PermissionError(errno.EACCES, "in use")

    with lock.locked(project):
        # A clock that moves only when the release sleeps, so that the second it tries for is counted, not waited.
        monkeypatch.setattr(time, "monotonic", lambda: clock[0])
        monkeypatch.setattr(time, "sleep", lambda seconds: clock.__setitem__(0, clock[0] + seconds))
        monkeypatch.setattr(os, "unlink", refused)
    monkeypatch.undo()
    assert 1.0 <= round(clock[0], 2) <= 1.05 and 20 <= len(calls) <= 22 and (project / LOCK).exists(), (clock, calls)


def test_a_lock_gone_before_its_release_is_no_error(project, capsys, monkeypatch):
    real = os.unlink

    def gone(path, *args, **kwargs):
        real(path, *args, **kwargs)
        if str(path).endswith(LOCK):
            raise FileNotFoundError(errno.ENOENT, "No such file or directory")

    monkeypatch.setattr(os, "unlink", gone)
    code, out = ask(project, capsys, "render")
    assert code == 0 and not (project / LOCK).exists(), out


def test_two_takes_on_a_stopped_clock_write_two_lines(project, monkeypatch):
    monkeypatch.setattr(time, "monotonic_ns", lambda: 1)
    monkeypatch.setattr(time, "strftime", lambda *args: "2026-12-02 10:00:00")
    with lock.locked(project):
        first = (project / LOCK).read_bytes()
    with lock.locked(project):
        second = (project / LOCK).read_bytes()
    assert first != second


@pytest.mark.parametrize("call, why, kind", [(None, None, "Busy"), ("open", errno.EROFS, "Refused"),
                                             ("write", errno.ENOSPC, "Refused")],
                         ids=["held", "not made", "its line not written"])
def test_only_a_lock_that_another_write_holds_is_a_refusal_of_its_own(project, monkeypatch, call, why, kind):
    """`watch` tries the write again only then: a lock that cannot be made may be made again before a page can."""
    def failing(*args, **kwargs):
        raise OSError(why, os.strerror(why))

    monkeypatch.setattr(lock, "WAIT", 0)
    if call:
        monkeypatch.setattr(lock.os, call, failing)
    else:
        (project / lock.LOCK).write_text("", encoding="utf-8")
    with pytest.raises(lock.Refused) as refusal:
        with lock.locked(project):
            pass
    assert refusal.type.__name__ == kind


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="no `os.symlink`")
def test_whatever_is_at_the_lock_s_place_stands_there(project):
    assert not lock.stands(project)
    os.symlink("nowhere", project / lock.LOCK)
    assert lock.stands(project)
    (project / lock.LOCK).unlink()
    (project / lock.LOCK).mkdir()
    assert lock.stands(project)
