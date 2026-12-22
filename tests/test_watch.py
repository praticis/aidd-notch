"""`watch` and the lock: a write refused because another holds the lock is made once the lock is free, with no change of
the data, and a refusal is said once for each change of the data."""
import errno
import os

import pytest
from conftest import swap

from aidd_notch import cli, lock, ops

links = pytest.mark.skipif(not hasattr(os, "symlink"), reason="no `os.symlink`")
LINE = "pid 1 on elsewhere, 2026-12-02 10:00:00, 1\n"
CHANGED, FREE = "the data changed", "] the lock is free"
REFUSED, WRITTEN = "`watch` tries again by itself once the lock is free", "pages written"
HELD = "another write holds .aidd-notch.lock"


@pytest.fixture
def looks(project, capsys, monkeypatch):
    """Runs `watch` for one look more than the acts given, each made between two looks: what it said, and how many
    times it asked for a write. Only the nap of `watch` takes an act: the lock naps too, on a file that Windows keeps
    busy, and the two share one `sleep`."""
    asked, real = [], ops.render
    monkeypatch.setattr(lock, "WAIT", 0)
    monkeypatch.setattr(ops, "render", lambda root: asked.append(root) or real(root))

    def run(*acts):
        left = iter([*acts, nothing])
        monkeypatch.setattr(cli.time, "sleep", lambda nap: next(left)() if nap == 0.5 else None)
        assert cli.main(["--root", str(project), "watch", "--rounds", str(len(acts) + 1)]) == 0
        return capsys.readouterr().out, len(asked)

    return run


def nothing():
    pass


def held(project, line=LINE):
    (project / lock.LOCK).write_text(line, encoding="utf-8")


def free(project):
    (project / lock.LOCK).unlink(missing_ok=True)


def edit(project, title="Shelf: the plan"):
    swap(project, "roadmap/map.toml", 'title = "Shelf: roadmap"', f'title = "{title}"')


def drawn(project):
    return "Shelf: the plan" in (project / "pages" / "ROADMAP.md").read_text(encoding="utf-8")


def said(out):
    return [out.count(text) for text in (CHANGED, FREE, REFUSED, WRITTEN)]


def test_a_write_the_lock_refused_is_made_once_the_lock_goes(project, looks):
    def change():
        held(project)
        edit(project)

    out, asked = looks(change, nothing, lambda: free(project), nothing, nothing)
    assert drawn(project) and said(out) == [2, 1, 1, 2] and asked == 3, out
    assert out.count("No finding.") == 2 and out.count("STALE PAGE") == 1, out
    assert out.index(HELD) < out.index(REFUSED) < out.index(FREE) < out.rindex(WRITTEN), out


def test_a_lock_there_at_the_start_is_waited_for_too(project, looks):
    held(project)
    edit(project)
    out, asked = looks(nothing, lambda: free(project), nothing)
    assert drawn(project) and said(out) == [1, 1, 1, 1] and asked == 2, out


@pytest.mark.parametrize("link", [False, pytest.param(True, marks=links)], ids=["a line", "a link to nothing"])
def test_a_lock_that_stands_is_said_once_for_each_change_of_the_data(project, looks, link):
    os.symlink("nowhere", project / lock.LOCK) if link else held(project)
    out, asked = looks(nothing, nothing, nothing, lambda: edit(project), nothing, nothing, nothing)
    assert said(out) == [2, 0, 2, 0] and asked == 2 and not drawn(project), out
    assert out.count(HELD) == 2, out


def test_a_lock_taken_again_by_another_write_is_not_said_again_and_still_waited_for(project, looks, monkeypatch):
    held(project)
    edit(project)

    def taken_after(root):
        there = os.path.lexists(root / lock.LOCK)
        if not there and not taken:
            taken.append(held(project, LINE.replace("pid 1 ", "pid 2 ")))
        return there

    taken = []
    monkeypatch.setattr(cli, "stands", taken_after, raising=False)
    out, asked = looks(lambda: free(project), nothing, nothing, lambda: free(project), nothing)
    assert drawn(project) and said(out) == [1, 1, 1, 1] and asked == 3, out


def test_a_lock_that_cannot_be_made_waits_for_a_change_of_the_data(project, looks, monkeypatch):
    """On a full disk a lock may be made again before a page can, and `watch` would stop at the first page."""
    real, shut = os.open, [True]

    def refusing(path, *args, **kwargs):
        if shut and os.path.basename(path) == lock.LOCK:
            raise OSError(errno.ENOSPC, os.strerror(errno.ENOSPC))
        return real(path, *args, **kwargs)

    monkeypatch.setattr(lock.os, "open", refusing)
    out, asked = looks(nothing, shut.clear, nothing, lambda: edit(project), nothing)
    assert out.count("cannot be taken") == 1 and said(out) == [2, 0, 0, 1] and asked == 2 and drawn(project), out


def test_a_write_another_cause_refused_waits_for_a_change_of_the_data(project, looks):
    page = project / "pages" / "ROADMAP.md"
    page.unlink()
    page.mkdir()
    out, asked = looks(nothing, page.rmdir, nothing, nothing)
    assert out.count("something stands in the way") == 1 and said(out) == [1, 0, 0, 0] and asked == 1, out


def test_a_write_that_went_through_is_not_made_again(project, looks):
    out, asked = looks(nothing, nothing, nothing)
    assert said(out) == [1, 0, 0, 1] and asked == 1, out


def test_a_change_of_the_data_settles_a_write_that_was_owed(project, looks):
    def freed_and_changed():
        free(project)
        edit(project)

    held(project)
    out, asked = looks(nothing, freed_and_changed, nothing, nothing)
    assert said(out) == [2, 0, 1, 1] and asked == 2 and drawn(project), out


@pytest.mark.parametrize("busy", [True, False], ids=["the lock held", "the lock free"])
def test_a_change_made_while_a_write_waits_or_runs_is_seen_at_the_next_look(project, looks, monkeypatch, busy):
    real, first = ops.render, [True]

    def saved_meanwhile(root):
        try:
            return real(root)
        finally:
            if first:
                first.clear()
                edit(project)

    if busy:
        held(project)
    monkeypatch.setattr(ops, "render", saved_meanwhile)
    out, _ = looks(nothing, nothing)
    assert said(out) == ([2, 0, 2, 0] if busy else [2, 0, 0, 2]) and drawn(project) != busy, out


def test_the_change_is_said_before_the_wait_for_the_lock(project, looks, capsys, monkeypatch):
    before = []
    monkeypatch.setattr(ops, "render", lambda root: before.append(capsys.readouterr().out) or 0)
    looks(nothing)
    assert CHANGED in before[0], before


def test_another_refusal_after_the_lock_is_said_once_and_not_tried_again(project, looks):
    held(project)
    page = project / "pages" / "ROADMAP.md"
    page.unlink()
    page.mkdir()
    out, asked = looks(nothing, lambda: free(project), nothing, page.rmdir, nothing)
    assert out.count("something stands in the way") == 1 and said(out) == [1, 1, 1, 0] and asked == 2, out
