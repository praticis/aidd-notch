"""Guarded writes: a lock around every write, no write that would leave its item with a finding, no date in the future
or off the calendar, a closing commit asked of git, and a closed card's proof that is not opened again."""
import errno
import os
import threading
import time
from pathlib import Path

import pytest
from conftest import B1_STATE, B2_STATE, ask, git, prove, put, state, swap, written

from two import committed

from aidd_notch import cli, lock, ops

LOCK = ".aidd-notch.lock"
B2_TICK_4 = '4 = { on = "2026-11-28", by = "agent", mark = "9ef714f0" }\n'


@pytest.fixture
def slow(monkeypatch):
    """The state's write held 0.3 s, so that two writes at once overlap; the calls are counted, so the overlap is real."""
    calls, real = [], ops.write

    def write(path, content):
        if path.parent.name == "state":
            calls.append(path.name)
            time.sleep(0.3)
        real(path, content)

    monkeypatch.setattr(ops, "write", write)
    return calls


def committed(root):
    """The copy as a git repository of its own, with one commit; its hash."""
    git(root, "init", "-q", "-b", "main")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    return git(root, "rev-parse", "HEAD").strip()


def ready(project, capsys):
    """B2 with every step ticked, its proofs written first: a card ready to close."""
    prove(project, "B2", 3, 4)
    for n in ("3", "4"):
        assert ask(project, capsys, "step", "B2", n, "--by", "agent")[0] == 0, n
    return project


def test_two_writes_at_once_lose_nothing(project, capsys, slow):
    prove(project, "B3", 1, 2)
    codes = {}

    def tick(n):
        try:
            codes[n] = cli.main(["--root", str(project), "step", "B3", n, "--by", "agent"])
        except Exception as error:   # a write that falls over is a write lost too
            codes[n] = repr(error)

    threads = [threading.Thread(target=tick, args=(n,)) for n in ("1", "2")]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()
    capsys.readouterr()
    assert len(slow) == 2 and codes == {"1": 0, "2": 0}, codes
    assert set(state(project, "B3")["done"]) == {"1", "2"}


def test_a_held_lock_makes_a_write_wait_then_refuse(project, capsys, monkeypatch):
    monkeypatch.setattr(lock, "WAIT", 0.2)
    prove(project, "B3", 1)
    put(project, LOCK, "pid 1 on elsewhere\n")
    before = written(project)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent")
    assert code == 2 and LOCK in out, out
    assert written(project) == before and (project / LOCK).read_text(encoding="utf-8") == "pid 1 on elsewhere\n"


def test_the_lock_is_held_while_writing_and_gone_after(project, capsys, monkeypatch):
    seen, real = [], ops.write

    def write(path, content):
        seen.append((project / LOCK).exists())
        real(path, content)

    monkeypatch.setattr(ops, "write", write)
    prove(project, "B3", 1, 2)
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    assert seen and all(seen) and not (project / LOCK).exists(), seen
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent")[0] == 2
    assert not (project / LOCK).exists()

    def full(path, content):
        raise OSError(errno.ENOSPC, "No space left on device")

    monkeypatch.setattr(ops, "write", full)
    with pytest.raises(OSError):
        ask(project, capsys, "step", "B3", "2", "--by", "agent")
    assert not (project / LOCK).exists()


def test_a_lock_that_cannot_be_made_is_a_refusal(project, capsys, monkeypatch):
    real = os.open

    def read_only(path, *args, **kwargs):
        if str(path).endswith(LOCK):
            raise OSError(errno.EROFS, "Read-only file system")
        return real(path, *args, **kwargs)

    monkeypatch.setattr(os, "open", read_only)
    code, out = ask(project, capsys, "render")
    assert code == 2 and "Read-only file system" in out, out


def test_check_does_not_wait_for_the_lock(project, capsys, monkeypatch):
    monkeypatch.setattr(lock, "WAIT", 60)
    put(project, LOCK, "pid 1 on elsewhere\n")
    start = time.monotonic()
    assert ask(project, capsys, "check")[0] == 0
    assert time.monotonic() - start < 30


def test_a_tick_without_its_proof_is_refused(project, capsys):
    before = written(project)
    code, out = ask(project, capsys, "step", "B2", "3", "--by", "agent")
    assert code == 2 and "cards/B2.toml: step 3: no proof holds `def withdraw`" in out, out
    assert written(project) == before


def test_a_tick_out_of_order_is_refused(project, capsys):
    prove(project, "B2", 4)
    before = written(project)
    code, out = ask(project, capsys, "step", "B2", "4", "--by", "agent")
    assert code == 2 and "cards/B2.toml: step 4 ticked before step 3" in out, out
    assert written(project) == before


def test_a_tick_on_a_stale_card_is_refused(project, capsys):
    prove(project, "B3", 1)
    swap(project, "roadmap/base.toml", "with one document per reader", "with one document for each reader")
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent")
    assert code == 2 and "cards/B3.toml: STALE CARD" in out, out
    assert "1" not in state(project, "B3").get("done", {})


def test_a_card_with_no_item_is_refused_without_a_traceback(project, capsys):
    card = (project / "cards" / "B3.toml").read_text(encoding="utf-8").replace('item = "B3"', 'item = "B9"')
    put(project, "cards/B9.toml", card)
    prove(project, "B3", 1)
    assert ask(project, capsys, "step", "B9", "1", "--by", "agent")[0] == 2
    put(project, "state/B9.toml", "[done]\n" + "".join(
        f'{n} = {{ on = "2026-11-28", by = "agent", mark = "{mark}" }}\n'
        for n, mark in (("1", "d91954a3"), ("2", "69ce9220"), ("3", "926e1943"))))
    code, out = ask(project, capsys, "close", "B9", "--by", "author", "--commit", "shelf@1234567")
    assert code == 2 and "cards/B9.toml: is the card of an item that does not exist" in out, out


def test_a_gap_of_two_is_refused_until_the_tick_out_of_place_goes(project, capsys):
    prove(project, "B2", 3, 4)
    first = B2_STATE.splitlines()[1]
    put(project, "state/B2.toml", f"[done]\n{first}\n{B2_TICK_4}")
    for n in ("2", "3"):
        code, out = ask(project, capsys, "step", "B2", n, "--by", "agent")
        assert code == 2 and "step 4 ticked before" in out, (n, out)
    put(project, "state/B2.toml", f"[done]\n{first}\n")
    for n in ("2", "3", "4"):
        assert ask(project, capsys, "step", "B2", n, "--by", "agent")[0] == 0, n


def test_two_steps_edited_are_ticked_again_one_at_a_time(project, capsys):
    prove(project, "B3", 1, 2)
    for n in ("1", "2"):
        assert ask(project, capsys, "step", "B3", n, "--by", "agent")[0] == 0, n
    swap(project, "cards/B3.toml", "and write the answer down", "and write down the answer")
    swap(project, "cards/B3.toml", "with no repeated document", "with no document twice")
    for n in ("1", "2"):
        code, out = ask(project, capsys, "step", "B3", n, "--again", "--by", "agent")
        assert code == 0, (n, out)
    assert "STEP CHANGED" not in ask(project, capsys, "check")[1]


@pytest.mark.parametrize("spoil, finding", [
    (lambda r: swap(r, "roadmap/base.toml", "withdrawing a book takes it off the list",
                    "withdrawing a book asks for the reason, and takes it off the list"), "cards/B2.toml: STALE CARD"),
    (lambda r: swap(r, "src/books/api.py", "def withdraw", "def lend"), "no proof holds `def withdraw`"),
], ids=["a stale card", "a proof gone"])
def test_a_closing_over_a_finding_is_refused(project, capsys, spoil, finding):
    ready(project, capsys)
    spoil(project)
    before = written(project)
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--commit", "shelf@1234567")
    assert code == 2 and finding in out, out
    assert written(project) == before


def test_a_closing_again_reads_the_proof_of_a_step_it_marks_again(project, capsys):
    """In its commit, not on the disk."""
    swap(project, "src/test_example.py", "def test_", "def check_")
    commit = committed(project)
    swap(project, "src/test_example.py", "def check_", "def test_")
    swap(project, "state/B1.toml", "3f9c2ab", commit)
    swap(project, "cards/B1.toml", "Write an example test that passes.", "Write one example test that passes.")
    code, out = ask(project, capsys, "close", "B1", "--again")
    assert code == 2 and f"- shelf@{commit}: no proof of step 2 holds `def test_`" in out, out
    assert (project / "state" / "B1.toml").read_text(encoding="utf-8") == B1_STATE.replace("3f9c2ab", commit)


def test_a_date_in_the_future_is_refused(project, capsys, monkeypatch):
    monkeypatch.setattr(ops, "today", lambda: "2026-12-02", raising=False)
    prove(project, "B3", 1)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent", "--on", "2026-12-03")
    assert code == 2 and "is in the future" in out, out
    ready(project, capsys)
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--on", "2026-12-03", "--commit", "shelf@1234567")
    assert code == 2 and "is in the future" in out, out


def test_the_day_itself_is_not_the_future(project, capsys, monkeypatch, known):
    monkeypatch.setattr(ops, "today", lambda: "2026-12-02")
    prove(project, "B3", 1)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent", "--on", "2026-12-03")
    assert code == 2 and "is in the future: today is 2026-12-02" in out, out
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent", "--on", "2026-12-02")[0] == 0
    ready(project, capsys)
    close = ("close", "B2", "--by", "author", "--on", "2026-12-02", "--commit", "shelf@1234567")
    assert ask(project, capsys, *close)[0] == 0
    assert state(project, "B3")["done"]["1"]["on"] == state(project, "B2")["closed"]["on"] == "2026-12-02"


def test_a_date_not_given_is_today(project, capsys, monkeypatch, known):
    monkeypatch.setattr(ops, "today", lambda: "2026-12-02")
    ready(project, capsys)
    assert ask(project, capsys, "close", "B2", "--by", "author", "--commit", "shelf@1234567")[0] == 0
    assert state(project, "B2")["done"]["4"]["on"] == state(project, "B2")["closed"]["on"] == "2026-12-02"


@pytest.mark.parametrize("on", ["tomorrow", "2026-12-9", "2999-02-30"])
def test_a_date_out_of_its_form_is_refused_as_that_and_not_as_the_future(project, capsys, monkeypatch, on):
    # Compared as text, a date is right only once it is known to be a day: each of these sorts after today.
    monkeypatch.setattr(ops, "today", lambda: "2026-12-20")
    prove(project, "B3", 1)
    before = written(project)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent", "--on", on)
    assert code == 2 and "would not be written" in out and "in the future" not in out, out
    assert written(project) == before


@pytest.fixture
def zone(request):
    with pytest.MonkeyPatch.context() as patch:
        patch.setenv("TZ", request.param)
        time.tzset()
        yield
    time.tzset()


# A day is the machine's, not UTC's: of two zones 26 hours apart, one is always on another day than UTC.
@pytest.mark.skipif(not hasattr(time, "tzset"), reason="Windows has no `tzset`")
@pytest.mark.parametrize("zone", ["UTC-14", "UTC+12"], indirect=True)
def test_today_is_the_day_of_the_machine_and_not_the_one_in_utc(zone):
    assert ops.today() == time.strftime("%Y-%m-%d")


def test_a_date_off_the_calendar_is_refused_and_found(project, capsys):
    prove(project, "B3", 1)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent", "--on", "2026-02-30")
    assert code == 2 and "no day of the calendar" in out, out
    put(project, "state/B3.toml", '[done]\n1 = { on = "2026-02-30", by = "agent", mark = "d91954a3" }\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "state/B3.toml: done 1: `on` is no day of the calendar" in out, out


def test_a_commit_its_git_does_not_have_is_refused(project, capsys):
    ready(project, capsys)
    committed(project)
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--commit", "shelf@" + "0" * 40)
    assert code == 2 and "no such commit" in out, out
    assert "closed" not in state(project, "B2")


def test_a_commit_its_git_has_closes(project, capsys):
    ready(project, capsys)
    head = committed(project)
    assert ask(project, capsys, "close", "B2", "--by", "author", "--commit", f"shelf@{head}")[0] == 0
    assert state(project, "B2")["closed"]["commits"] == [f"shelf@{head}"]


def test_a_root_outside_git_cannot_reach_a_commit(project, capsys):
    ready(project, capsys)
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--commit", "shelf@1234567")
    assert code == 2 and "cannot be reached" in out, out


def test_no_git_to_ask_cannot_reach_a_commit(project, capsys, monkeypatch, tmp_path):
    ready(project, capsys)
    head = committed(project)
    monkeypatch.setenv("PATH", str(tmp_path / "nothing"))
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--commit", f"shelf@{head}")
    assert code == 2 and "cannot be reached" in out, out


def test_a_shallow_clone_cannot_reach_an_older_commit(project, capsys, tmp_path):
    first = committed(project)
    (project / "notes.txt").write_text("a second commit\n", encoding="utf-8")
    git(project, "add", "-A")
    git(project, "commit", "-q", "-m", "second")
    clone = tmp_path / "clone"
    git(tmp_path, "clone", "-q", "--depth", "1", f"file://{project}", str(clone))
    ready(clone, capsys)
    code, out = ask(clone, capsys, "close", "B2", "--by", "author", "--commit", f"shelf@{first}")
    assert code == 2 and "cannot be reached" in out, out


def test_a_commit_of_a_repository_the_card_does_not_name_is_refused(project, capsys):
    ready(project, capsys)
    head = committed(project)
    code, out = ask(project, capsys, "close", "B2", "--by", "author", "--commit", f"elsewhere@{head}")
    assert code == 2 and "not this card's repository" in out, out


def test_a_closing_again_asks_only_the_commits_it_is_given(project, capsys):
    assert ask(project, capsys, "close", "B1", "--again")[0] == 0
    committed(project)
    code, out = ask(project, capsys, "close", "B1", "--again", "--commit", "shelf@" + "0" * 40)
    assert code == 2 and "no such commit" in out, out
    assert state(project, "B1")["closed"]["commits"] == ["shelf@3f9c2ab"]


def test_a_closed_card_is_not_failed_by_today_s_files(project, capsys):
    """A closed card's proof is not opened again: its closing attests it. An open card's still is."""
    swap(project, "ci/pipeline.yml", "pytest", "unittest")
    swap(project, "src/books/model.py", "class Book", "class Volume")
    out = ask(project, capsys, "check")[1]
    assert "cards/B1.toml: step 1" not in out and "cards/B2.toml: step 1: no proof holds `class Book`" in out, out


def test_the_lock_is_kept_out_of_git():
    gitignore = Path(__file__).resolve().parents[1] / ".gitignore"
    assert LOCK in gitignore.read_text(encoding="utf-8").splitlines()
