"""The project's lock: a write holds it from its first read to its last page, and a write that finds it held waits for
it, then refuses."""
from __future__ import annotations

import contextlib
import os
import socket
import time
from collections.abc import Iterator
from pathlib import Path

from aidd_notch.store import Refused

# The lock a write holds from its first read to its last page: at the project's root, out of the folders `render`
# deletes, and kept out of git. `WAIT` is read when a write starts.
LOCK, WAIT = ".aidd-notch.lock", 5.0


@contextlib.contextmanager
def locked(root: Path) -> Iterator[None]:
    """Holds the project's lock while a write runs, and releases it on any way out but a killed process. Two writes at
    once would each read the state before the other wrote it, and one tick would be lost."""
    path = root / LOCK
    mine = f"pid {os.getpid()} on {socket.gethostname()}, {time.strftime('%Y-%m-%d %H:%M:%S')}, {time.monotonic_ns()}\n"
    take(path, mine)
    try:
        yield
    finally:
        with contextlib.suppress(OSError):
            if path.read_text(encoding="utf-8") == mine:
                path.unlink()


def take(path: Path, mine: str) -> None:
    """Creates the lock with `O_EXCL`, or waits for the write that holds it, then refuses. On a local disk, creating a
    file that must not exist is one step that two writes never both win; a `flock`, which a killed process would free,
    is not seen from a Mac's containers. It never breaks a lock: only a person can tell a slow write from a killed one,
    two writes that waited would both break an old one and both hold it, and a pid means nothing on another host or
    in a container."""
    end = time.monotonic() + WAIT
    while True:
        try:
            handle = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o644)
        except FileExistsError:
            if time.monotonic() >= end:
                raise Refused(held(path)) from None
            time.sleep(0.05)
            continue
        except OSError as why:
            raise Refused(f"the lock {LOCK} cannot be taken: {why.strerror}") from None
        with os.fdopen(handle, "w", encoding="utf-8") as out:
            out.write(mine)
        return


def held(path: Path) -> str:
    try:
        age, who = time.time() - path.stat().st_mtime, path.read_text(encoding="utf-8").strip()
    except OSError:
        age, who = 0.0, "gone since"
    return (f"another write holds {LOCK} ({who}; {age:.0f} s old): wait for it, or, if no write is running, a killed "
            f"command left it: delete it")
