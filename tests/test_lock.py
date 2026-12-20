"""The project's lock: whom it names, and that a write frees only its own."""

import itertools
import os
import socket
import time

from conftest import ask, prove, put

from aidd_notch import store

LOCK = ".aidd-notch.lock"


def test_the_refusal_names_who_holds_the_lock(project, capsys, monkeypatch):
    monkeypatch.setattr(store, "WAIT", 0.2, raising=False)
    prove(project, "B3", 1)
    put(project, LOCK, "pid 1 on elsewhere, 2026-12-02 10:00:00, 1\n")
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent")
    assert code == 2 and f"another write holds {LOCK} (pid 1 on elsewhere" in out, out


def test_the_lock_names_the_process_and_its_host(project, monkeypatch):
    monkeypatch.setattr(socket, "gethostname", lambda: "somewhere")
    with store.locked(project):
        line = (project / LOCK).read_text(encoding="utf-8")
    assert line.startswith(f"pid {os.getpid()} on somewhere, "), line


def test_a_lock_that_is_no_longer_ours_is_left_alone(project, monkeypatch):
    # Two takes in a row can share a tick of a coarse clock; a count keeps their lines apart.
    monkeypatch.setattr(time, "monotonic_ns", itertools.count(1).__next__)
    first, second = store.locked(project), store.locked(project)
    first.__enter__()
    (project / LOCK).unlink()
    second.__enter__()
    line = (project / LOCK).read_text(encoding="utf-8")
    first.__exit__(None, None, None)
    assert (project / LOCK).read_text(encoding="utf-8") == line
    second.__exit__(None, None, None)
    assert not (project / LOCK).exists()
