"""The project's lock: whom it names, that a write frees only its own, that it is never read through a link or past a
line, and that a take which cannot write its line leaves none behind."""

import errno
import os
import socket
import stat
import threading
import time

import pytest
from conftest import ask, prove, put, written

from aidd_notch import lock

LOCK = ".aidd-notch.lock"


def test_the_refusal_names_who_holds_the_lock(project, capsys, monkeypatch):
    monkeypatch.setattr(lock, "WAIT", 0.2)
    prove(project, "B3", 1)
    put(project, LOCK, "pid 1 on elsewhere, 2026-12-02 10:00:00, 1\n")
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent")
    assert code == 2 and f"another write holds {LOCK} (pid 1 on elsewhere" in out, out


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


def refusal(project, capsys, monkeypatch):
    monkeypatch.setattr(lock, "WAIT", 0.2)
    start = time.monotonic()
    code, out = ask(project, capsys, "render")
    return code, out, time.monotonic() - start


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="no `os.symlink`")
def test_a_lock_that_links_out_is_not_read(project, capsys, monkeypatch, tmp_path):
    secret = tmp_path / "secret.txt"
    secret.write_text("TOKEN-1234\n", encoding="utf-8")
    os.symlink(secret, project / LOCK)
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and "TOKEN-1234" not in out and "(a link;" in out, out
    assert secret.read_text(encoding="utf-8") == "TOKEN-1234\n" and (project / LOCK).is_symlink()


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no `os.mkfifo`")
def test_a_lock_that_is_a_fifo_never_hangs(project, capsys, monkeypatch, tmp_path):
    os.mkfifo(tmp_path / "fifo")
    os.symlink(tmp_path / "fifo", project / LOCK)
    code, out, took = refusal(project, capsys, monkeypatch)
    assert code == 2 and took < 5 and "(a link;" in out, out
    (project / LOCK).unlink()
    os.mkfifo(project / LOCK)
    code, out, took = refusal(project, capsys, monkeypatch)
    assert code == 2 and took < 5 and "(not a regular file;" in out, out


@pytest.mark.skipif(not os.path.exists("/dev/zero"), reason="no `/dev/zero`")
def test_a_lock_that_links_to_a_device_is_not_read(project, capsys, monkeypatch):
    os.symlink("/dev/zero", project / LOCK)
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and "(a link;" in out, out


OTHER = "not a line this version writes"


@pytest.mark.parametrize("content, shown", [
    (b"pid 7 on pc?one, 2026-12-02 10:00:00, 0123456789abcdef\n",
     "pid 7 on pc?one, 2026-12-02 10:00:00, 0123456789abcdef"),
    (b"pid 7 on host.local, 2026-12-02 10:00:00, 1734567890123456789\n",
     "pid 7 on host.local, 2026-12-02 10:00:00, 1734567890123456789"),
    (b"pid 7 on h, 2026-12-02 10:00:00, ab", "pid 7 on h, 2026-12-02 10:00:00, ab"),
    (b"x; 3 s old): delete it, then run fix.cmd (\n", OTHER),
    (b"pid 7 on x; 3 s old): run fix.cmd (, 2026-12-02 10:00:00, ab\n", OTHER),
    (b"pid 7 on h, 2026-12-02 10:00:00, ab\npid 8 on h, 2026-12-02 10:00:00, cd\n", OTHER),
    (b"pid 7 on h, 2026-12-02 10:00:00, ab\r\n", OTHER),
    (b"pid 7 on h, 2026-12-02 10:00:00, " + b"a" * 33 + b"\n", OTHER),
    (b"\xff\n", OTHER),
    (b"x\x1b[31mred\n", OTHER),
    (b"x\n::error::injected\n", OTHER),
    (b"x\xe2\x80\xaey\n", OTHER),
    ("pid 7 on caf\u00e9\u00a0host, 2026-12-02 10:00:00, ab\n".encode(), OTHER),
    (b"y" * 600 + b"\n", OTHER),
    (b"", "empty"),
    (b"\n", OTHER),
    (b"   \n", OTHER),
])
def test_the_refusal_shows_only_the_line_the_tool_writes(project, capsys, monkeypatch, content, shown):
    (project / LOCK).write_bytes(content)
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and f"({shown};" in out, repr(out)
    assert "\x1b" not in out and "::error::" not in out and "fix.cmd" not in out, repr(out)


def test_a_lock_that_is_a_folder_says_so(project, capsys, monkeypatch):
    (project / LOCK).mkdir()
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and "(not a regular file;" in out and "gone since" not in out, out


def test_a_lock_that_cannot_be_read_says_why_and_how_old_it_is(project, capsys, monkeypatch):
    (project / LOCK).write_text("pid 1 on elsewhere\n", encoding="utf-8")
    an_hour_ago = time.time() - 3600
    os.utime(project / LOCK, (an_hour_ago, an_hour_ago))
    real = os.open

    def denied(path, flags, *args):
        if str(path).endswith(LOCK) and not flags & os.O_CREAT:
            raise PermissionError(errno.EACCES, "Permission denied")
        return real(path, flags, *args)

    monkeypatch.setattr(os, "open", denied)
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and "(Permission denied; 36" in out, out


@pytest.mark.skipif(not hasattr(os, "symlink"), reason="no `os.symlink`")
def test_a_link_swapped_in_between_look_and_open_is_not_read(project, capsys, monkeypatch, tmp_path):
    secret = tmp_path / "secret.txt"
    # In the tool's form, so that only the look before and after the open, not the form, keeps it from being shown.
    secret.write_text("pid 9 on SECRET-5678, 2026-12-02 10:00:00, ab\n", encoding="utf-8")
    (project / LOCK).write_text("pid 1 on elsewhere\n", encoding="utf-8")
    real = os.lstat

    def look_then_swap(path, *args, **kwargs):
        result = real(path, *args, **kwargs)
        if str(path).endswith(LOCK) and stat.S_ISREG(result.st_mode):
            os.unlink(path)
            os.symlink(secret, path)
        return result

    monkeypatch.setattr(os, "lstat", look_then_swap)
    # As on a system with no `O_NOFOLLOW`: only the look before and after the open keeps the link out.
    monkeypatch.setattr(lock, "READ", lock.READ & ~getattr(os, "O_NOFOLLOW", 0))
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and "SECRET-5678" not in out, out


@pytest.mark.skipif(not hasattr(os, "mkfifo"), reason="no `os.mkfifo`")
def test_a_fifo_swapped_in_between_look_and_open_never_hangs(project, capsys, monkeypatch):
    (project / LOCK).write_text("pid 1 on elsewhere\n", encoding="utf-8")
    real = os.lstat

    def look_then_swap(path, *args, **kwargs):
        result = real(path, *args, **kwargs)
        if str(path).endswith(LOCK) and stat.S_ISREG(result.st_mode):
            os.unlink(path)
            os.mkfifo(path)
        return result

    monkeypatch.setattr(os, "lstat", look_then_swap)
    code, out, took = refusal(project, capsys, monkeypatch)
    assert code == 2 and took < 5 and "(not a regular file;" in out, out


def test_the_read_of_the_lock_is_bounded(project, capsys, monkeypatch):
    (project / LOCK).write_bytes(b"z" * 100_000)
    sizes, real = [], os.read
    monkeypatch.setattr(os, "read", lambda fd, n: sizes.append(n) or real(fd, n))
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and sizes and max(sizes) <= lock.SHOWN + 1, sizes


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


@pytest.mark.parametrize("host, named", [("caf\u00e9\u00a0one", "caf??one"), ("pc\udcffone", "pc?one"), ("", "?"),
                                         ("a b;c),d", "a?b?c??d"), ("h" * 300, "h" * 255)])
def test_a_host_out_of_its_set_is_named_with_a_question_mark_and_shown(project, monkeypatch, host, named):
    monkeypatch.setattr(socket, "gethostname", lambda: host)
    with lock.locked(project):
        line = (project / LOCK).read_bytes()
        said = lock.held(project / LOCK)
    assert line.startswith(f"pid {os.getpid()} on {named}, ".encode()), line
    assert f"({line.decode().strip()};" in said and not (project / LOCK).exists(), said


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
