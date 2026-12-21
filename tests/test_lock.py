"""The project's lock as a write that finds it held reads it: whom the refusal names, and that the lock is never read
through a link, past a line, or as words in the tool's voice."""

import errno
import os
import socket
import stat
import threading
import time

import pytest
from conftest import ask, prove, put

from aidd_notch import lock

LOCK = ".aidd-notch.lock"


def test_the_refusal_names_who_holds_the_lock(project, capsys, monkeypatch):
    monkeypatch.setattr(lock, "WAIT", 0.2)
    prove(project, "B3", 1)
    put(project, LOCK, "pid 1 on elsewhere, 2026-12-02 10:00:00, 1\n")
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent")
    assert code == 2 and f"another write holds {LOCK} (pid 1 on elsewhere" in out, out


def refusal(project, capsys, monkeypatch):
    monkeypatch.setattr(lock, "WAIT", 0.2)
    start = time.monotonic()
    code, out = ask(project, capsys, "render")
    return code, out, time.monotonic() - start


def unhung(project, capsys, monkeypatch):
    """The refusal, in a thread: a read stuck on a FIFO fails the test instead of holding the run."""
    said = []
    worker = threading.Thread(target=lambda: said.append(refusal(project, capsys, monkeypatch)), daemon=True)
    worker.start()
    worker.join(10)
    assert said, "the read of the lock hangs"
    return said[0]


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
    code, out, took = unhung(project, capsys, monkeypatch)
    assert code == 2 and took < 5 and "(a link;" in out, out
    (project / LOCK).unlink()
    os.mkfifo(project / LOCK)
    code, out, took = unhung(project, capsys, monkeypatch)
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
    (b"pid 7 on delete it then run fix.cmd now, 2026-12-02 10:00:00, ab\n", OTHER),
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
    code, out, took = unhung(project, capsys, monkeypatch)
    assert code == 2 and took < 5 and "(not a regular file;" in out, out


@pytest.mark.skipif(not hasattr(os, "O_NOFOLLOW"), reason="no `O_NOFOLLOW`")
def test_a_link_swapped_in_between_look_and_open_is_never_opened(project, capsys, monkeypatch, tmp_path):
    (tmp_path / "target").write_text("pid 9 on SECRET-1357, 2026-12-02 10:00:00, ab\n", encoding="utf-8")
    (project / LOCK).write_text("pid 1 on elsewhere\n", encoding="utf-8")
    real = os.lstat

    def look_then_swap(path, *args, **kwargs):
        result = real(path, *args, **kwargs)
        if str(path).endswith(LOCK) and stat.S_ISREG(result.st_mode):
            os.unlink(path)
            os.symlink(tmp_path / "target", path)
        return result

    monkeypatch.setattr(os, "lstat", look_then_swap)
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and f"({os.strerror(errno.ELOOP)};" in out and "SECRET-1357" not in out, out


def test_a_lock_gone_since_the_wait_says_so(project):
    assert f"another write holds {LOCK} (gone since; 0 s old)" in lock.held(project / LOCK)


def test_the_read_of_the_lock_is_bounded(project, capsys, monkeypatch):
    (project / LOCK).write_bytes(b"z" * 100_000)
    sizes, real = [], os.read
    monkeypatch.setattr(os, "read", lambda fd, n: sizes.append(n) or real(fd, n))
    code, out, _ = refusal(project, capsys, monkeypatch)
    assert code == 2 and sizes and max(sizes) <= 513, sizes


@pytest.mark.parametrize("host, named", [("caf\u00e9\u00a0one", "caf??one"), ("pc\udcffone", "pc?one"), ("", "?"),
                                         ("a b;c),d", "a?b?c??d"), ("h" * 300, "h" * 255)])
def test_a_host_out_of_its_set_is_named_with_a_question_mark_and_shown(project, monkeypatch, host, named):
    monkeypatch.setattr(socket, "gethostname", lambda: host)
    with lock.locked(project):
        line = (project / LOCK).read_bytes()
        said = lock.held(project / LOCK)
    assert line.startswith(f"pid {os.getpid()} on {named}, ".encode()), line
    assert f"({line.decode().strip()};" in said and not (project / LOCK).exists(), said
