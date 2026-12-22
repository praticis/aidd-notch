"""The project's lock: a write holds it from its first read to its last page, and a write that finds it held waits for
it, then refuses, saying what it holds when that is the line the tool writes."""
from __future__ import annotations

import contextlib
import errno
import os
import re
import secrets
import socket
import stat
import time
from collections.abc import Iterator
from pathlib import Path

from aidd_notch.store import Refused

# The lock a write holds from its first read to its last page: at the project's root, out of the folders `render`
# deletes, and kept out of git. `WAIT` is read when a write starts.
LOCK, WAIT = ".aidd-notch.lock", 5.0
# More than any line the tool writes, and little enough that a lock which is no lock is never read whole.
SHOWN = 512
# Bytes, never text, where the system tells them apart: a text write on Windows would end the line with `\r\n`.
MADE = os.O_CREAT | os.O_EXCL | os.O_WRONLY | getattr(os, "O_BINARY", 0)
# A read that follows no link and waits for no writer, where the system has the flags.
READ = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)
# The line the tool writes, and the only one a refusal shows: anything else in the lock was not written by the tool,
# and shown there it would speak in the tool's voice. The value is the clock's digits in the versions before the token.
FORM = re.compile(rb"pid [0-9]{1,10} on [A-Za-z0-9._?-]{1,255}, [0-9]{4}-[0-9]{2}-[0-9]{2} [0-9]{2}:[0-9]{2}:[0-9]{2}, "
                  rb"[0-9a-f]{1,32}\n?")


class Busy(Refused):
    """Another write holds the lock: nothing was read or written, and no change of the data mends it."""


@contextlib.contextmanager
def locked(root: Path) -> Iterator[None]:
    """Holds the project's lock while a write runs, and releases it on any way out but a killed process. Two writes at
    once would each read the state before the other wrote it, and one tick would be lost. A random token ends the line,
    so that no two takes write the same one, whatever the clock, the pid or the host."""
    path = root / LOCK
    host, now = named(socket.gethostname()), time.strftime("%Y-%m-%d %H:%M:%S")
    line = f"pid {os.getpid()} on {host}, {now}, {secrets.token_hex(8)}\n".encode("ascii")
    take(path, line)
    try:
        yield
    finally:
        if ours(path, line):
            release(path)


def stands(root: Path) -> bool:
    """Whether something is at the lock's place: a look, which takes nothing and says nothing of the next moment."""
    return os.path.lexists(root / LOCK)


def named(host: str) -> str:
    """The host as the line names it: in a set of characters that is the same in every Python, and no longer than the
    form takes, so that the line has the form a refusal shows; any other character, and a host with no name, is a
    `?`."""
    return (re.sub(r"[^A-Za-z0-9._-]", "?", host) or "?")[:255]


def take(path: Path, line: bytes) -> None:
    """Creates the lock with `O_EXCL`, or waits for the write that holds it, then refuses. On a local disk, creating a
    file that must not exist is one step that two writes never both win; a `flock`, which a killed process would free,
    is not seen from a Mac's containers. It never breaks a lock: only a person can tell a slow write from a killed one,
    two writes that waited would both break an old one and both hold it, and a pid means nothing on another host or
    in a container."""
    end = time.monotonic() + WAIT
    while True:
        try:
            handle = os.open(path, MADE, 0o644)
        except FileExistsError:
            if time.monotonic() >= end:
                raise Busy(held(path)) from None
            time.sleep(0.05)
            continue
        except OSError as why:
            raise Refused(f"the lock {LOCK} cannot be taken: {why.strerror}") from None
        written(path, handle, line)
        return


def written(path: Path, handle: int, line: bytes) -> None:
    """The lock's line, whole: a lock left empty or cut would hold every write after it, so a take whose line fails, or
    that is stopped while it writes it, deletes the file it made. Only that file: it is compared with what stands at
    the path while it is still open, since a person may have deleted the lock and another write taken it, and a file
    closed may give its number to the next one made."""
    same = False
    try:
        try:
            while line:
                if not (n := os.write(handle, line)):
                    raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
                line = line[n:]
        finally:
            same = itself(path, handle)
            os.close(handle)
    except BaseException as why:
        if same:
            release(path)
        if isinstance(why, OSError):
            raise Refused(f"the lock {LOCK} cannot be taken: {why.strerror}") from None
        raise


def itself(path: Path, handle: int) -> bool:
    """Whether what stands at the path is the file open at the handle."""
    try:
        at, made = os.lstat(path), os.fstat(handle)
    except OSError:
        return False
    return (at.st_dev, at.st_ino) == (made.st_dev, made.st_ino)


def ours(path: Path, line: bytes) -> bool:
    """Whether the lock still holds this write's line: read with no link followed, as many bytes as the line and one."""
    try:
        if not stat.S_ISREG(os.lstat(path).st_mode):
            return False
        handle = os.open(path, READ)
    except OSError:
        return False
    try:
        return os.read(handle, len(line) + 1) == line
    except OSError:
        return False
    finally:
        os.close(handle)


def release(path: Path) -> None:
    """Deletes the lock. On Windows a reader that has it open keeps it from being deleted, so the delete is tried again
    for 1 s; past that the lock stays, best effort, and a person deletes it."""
    end = time.monotonic() + 1.0
    while True:
        try:
            os.unlink(path)
            return
        except PermissionError:
            if time.monotonic() >= end:
                return
            time.sleep(0.05)
        except OSError:
            return


def held(path: Path) -> str:
    data, why, age = looked(path)
    shown = line_of(data) if data is not None else why
    return (f"another write holds {LOCK} ({shown}; {age:.0f} s old): wait for it, or, if no write is running, a killed "
            f"command left it: delete it")


def looked(path: Path) -> tuple[bytes | None, str, float]:
    """What the lock holds, or why it is not read, and its age. It is looked at before it is opened, and opened with no
    link followed and no wait for a writer; what was opened must be what was looked at, for a system with no
    `O_NOFOLLOW`, where a link put there between the two would be followed."""
    old = 0.0
    try:
        before = os.lstat(path)
        old = age(before)
        if not stat.S_ISREG(before.st_mode):
            return None, "a link" if stat.S_ISLNK(before.st_mode) else "not a regular file", old
        handle = os.open(path, READ)
    except FileNotFoundError:
        return None, "gone since", 0.0
    except OSError as why:
        return None, why.strerror or "unreadable", old
    try:
        now = os.fstat(handle)
        same = stat.S_ISREG(now.st_mode) and (now.st_dev, now.st_ino) == (before.st_dev, before.st_ino)
        return (os.read(handle, SHOWN + 1) if same else None), "not a regular file", old
    except OSError as why:
        return None, why.strerror or "unreadable", old
    finally:
        os.close(handle)


def line_of(data: bytes) -> str:
    """The lock's line, when it is the line the tool writes; else why not."""
    if not data:
        return "empty"
    return data.removesuffix(b"\n").decode("ascii") if FORM.fullmatch(data) else "not a line this version writes"


def age(seen: os.stat_result) -> float:
    return time.time() - seen.st_mtime
