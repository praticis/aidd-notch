"""The state of the work in `state/<ID>.toml`, written only by the tool: its shape, the one form it is written in, the
commands that write it, and the example's own state. The rules that compare it with the card and the item are in
`test_state_rules.py`."""
import re
import tomllib
from pathlib import Path

import pytest
from conftest import B1_STATE, B1_STEP_1, B2_STATE, ask, cards, proven, put, state, swap, written

from two import committed

from aidd_notch import cli, marks, model, store


@pytest.fixture
def project(project):
    """The example's copy, with the steps these tests tick proven first."""
    return proven(project)

def test_the_state_holds_its_keys_and_no_other():
    assert set(model.STATE) == {"done", "closed"}
    assert set(model.TICK) == {"on", "by", "mark", "found_ready"}
    assert set(model.CLOSING) == {"on", "by", "item_mark", "commits", "no_card"}


def test_who_is_one_lowercase_word():
    who = model.FORMS["who"]
    assert all(re.fullmatch(who, good) for good in ("agent", "author", "a-reviewer2"))
    assert not any(re.fullmatch(who, bad) for bad in ("an agent", "_x_", "Agent", "agent, session 2", "a" * 33))


def test_a_date_and_a_step_number_are_written_in_ascii_digits():
    assert re.fullmatch(model.FORMS["date"], "2026-12-01")
    assert not re.fullmatch(model.FORMS["date"], "٢٠٢٦-١٢-٠١")
    assert all(re.fullmatch(model.FORMS["number"], n) for n in ("1", "9", "12"))
    assert not any(re.fullmatch(model.FORMS["number"], n) for n in ("0", "01", "1_0", "٣"))


def test_a_step_mark_follows_its_three_fields_only():
    step = {"do": "Write it.", "proof": ["a.py"], "proof_has": ["def a"]}
    assert marks.step_mark(step) == marks.mark(step)
    assert marks.step_mark(step | {"done": {"on": "2026-12-01"}}) == marks.step_mark(step)
    assert marks.step_mark(step | {"do": "Write it again."}) != marks.step_mark(step)
    assert marks.step_mark({"do": "Write it.", "proof": ["a.py"]}) != marks.step_mark(step)


PLANTED = [
    ("a who of two words", '[done]\n1 = { on = "2026-12-01", by = "an agent", mark = "d91954a3" }\n',
     "state/B3.toml: done 1: `by` does not have the form of who"),
    ("a short mark", '[done]\n1 = { on = "2026-12-01", by = "agent", mark = "d9195" }\n',
     "state/B3.toml: done 1: `mark` does not have the form of mark"),
    ("the proof repeated", '[done]\n1 = { on = "2026-12-01", by = "agent", mark = "d91954a3", proof = ["x"] }\n',
     "state/B3.toml: done 1: unknown key `proof`"),
    ("a key that is no step", '[done]\nx = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n',
     "state/B3.toml: done: `x` is not a step number"),
    ("a step number written twice over", '[done]\n01 = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n',
     "state/B3.toml: done: `01` is not a step number"),
    ("a closing with no item mark", '[closed]\non = "2026-12-01"\nby = "author"\ncommits = ["shelf@3f9c2ab"]\n',
     "state/B3.toml: closed: `item_mark` is missing"),
    ("a who of two lines", '[done]\n1 = { on = "2026-12-01", by = "a\\ngent", mark = "d91954a3" }\n',
     "state/B3.toml: done 1: `by`: holds more than one line"),
    ("a closing with no commit", '[closed]\non = "2026-12-01"\nby = "author"\nitem_mark = "f1d2bf2a"\ncommits = []\n',
     "state/B3.toml: closed: `commits` is empty"),
]


@pytest.mark.parametrize("text, finding", [case[1:] for case in PLANTED], ids=[case[0] for case in PLANTED])
def test_a_state_out_of_its_shape_is_a_finding(project, capsys, text, finding):
    put(project, "state/B3.toml", text)
    code, out = ask(project, capsys, "check")
    assert code == 1 and finding in out, out


def test_the_state_is_written_in_one_form_that_reads_back_the_same():
    record = {"done": {"10": {"on": "2026-12-01", "by": "agent", "mark": "0123abcd"},
                       "2": {"on": "2026-11-30", "by": "author", "mark": "89abcdef", "found_ready": True}},
              "closed": {"on": "2026-12-01", "by": "author", "item_mark": "a7d58aea", "commits": ["shelf@3f9c2ab"]}}
    text = store.state_text(record)
    assert text == ('[done]\n2 = { on = "2026-11-30", by = "author", mark = "89abcdef", found_ready = true }\n'
                    '10 = { on = "2026-12-01", by = "agent", mark = "0123abcd" }\n\n[closed]\non = "2026-12-01"\n'
                    'by = "author"\nitem_mark = "a7d58aea"\ncommits = ["shelf@3f9c2ab"]\n')
    assert tomllib.loads(text) == record


def test_the_tool_never_writes_a_card(project, capsys, known):
    before = cards(project)
    for args in (("step", "B2", "3", "--by", "agent"), ("step", "B2", "4", "--by", "agent"),
                 ("close", "B2", "--by", "author", "--on", "2026-11-30", "--commit", "shelf@1234567"),
                 ("close", "B2", "--again"),
                 ("step", "B3", "2", "--by", "agent"), ("step", "B3", "2", "--again", "--by", "author")):
        assert ask(project, capsys, *args)[0] == 0, args
    assert cards(project) == before
    assert state(project, "B2")["closed"] == {"on": "2026-11-30", "by": "author", "item_mark": "a7d58aea",
                                              "commits": ["shelf@1234567"]}
    assert state(project, "B3")["done"]["2"]["by"] == "author"


@pytest.mark.parametrize("by", ["agent\x7f", "agent\nx", "\udc80", "an agent"], ids=["a DEL", "two lines", "a surrogate",
                                                                                       "two words"])
def test_a_value_out_of_its_form_is_refused_and_nothing_is_written(project, capsys, by):
    before = written(project)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", by)
    assert code == 2 and "would not be written" in out, out
    assert written(project) == before and not (project / "state" / "B3.toml").exists()


def test_an_empty_date_is_refused_and_not_taken_for_today(project, capsys):
    before = written(project)
    code, out = ask(project, capsys, "step", "B3", "1", "--by", "agent", "--on", "")
    assert code == 2 and "would not be written" in out, out
    assert written(project) == before and not (project / "state" / "B3.toml").exists()


def add_b1_step(root):
    path = root / "cards" / "B1.toml"
    path.write_text(path.read_text(encoding="utf-8") + '\n[[step]]\ndo = "Write a second test."\nproof = ["src/test_example.py"]\n',
                    encoding="utf-8", newline="\n")


REFUSED = [
    ("a ticked step, ticked again", [("step", "B2", "1", "--by", "agent")], "--again"),
    ("again, on a step not ticked", [("step", "B3", "1", "--again", "--by", "agent")], "not ticked"),
    ("a step of a closed item", [("step", "B1", "1", "--by", "agent")], "is closed"),
    ("a closed item, closed again", [("close", "B1", "--by", "author", "--commit", "shelf@1234567")], "is closed"),
    ("again, on an item not closed", [("close", "B2", "--again")], "not closed"),
    ("a closing with no one", [("step", "B2", "3", "--by", "agent"), ("step", "B2", "4", "--by", "agent"),
                               ("close", "B2", "--commit", "shelf@1234567")], "needs --by"),
    ("a closing with no commit", [("step", "B2", "3", "--by", "agent"), ("step", "B2", "4", "--by", "agent"),
                                  ("close", "B2", "--by", "author")], "needs a --commit"),
    ("again, with who or when", [("close", "B1", "--again", "--by", "author")], "keeps who closed"),
    ("again, with a date", [("close", "B1", "--again", "--on", "2026-12-02")], "keeps who closed"),
    ("a closed item, closed with no one", [("close", "B1", "--commit", "shelf@1234567")], "B1 is closed"),
    ("again, with who, on an item not closed", [("close", "B2", "--again", "--by", "author")], "B2 is not closed"),
    ("a step of a closed item, again", [("step", "B1", "1", "--again", "--by", "agent")], "B1 is closed"),
    ("again, with the steps swapped", [lambda r: swap(r, "cards/B1.toml", B1_STEP_1, ""),
                                       lambda r: (r / "cards/B1.toml").write_text(
                                           (r / "cards/B1.toml").read_text(encoding="utf-8") + "\n" + B1_STEP_1.rstrip()
                                           + "\n", encoding="utf-8", newline="\n"),
                                       ("close", "B1", "--again")], "step 1 of B1 moved to step 2"),
    ("again, with a step added", [add_b1_step, ("close", "B1", "--again")], "every step ticked"),
    ("again, with who and a step added", [add_b1_step, ("close", "B1", "--again", "--by", "author")],
     "every step ticked"),
    ("a closed item with a step added, closed again", [add_b1_step, ("close", "B1", "--by", "author", "--commit",
                                                                      "shelf@1234567")], "B1 is closed"),
    ("open steps, closed with no one", [("close", "B2", "--commit", "shelf@1234567")], "every step ticked"),
    ("open steps, closed with no commit", [("close", "B2", "--by", "author")], "every step ticked"),
    ("again, with a step put before the ticked ones",
     [lambda r: swap(r, "cards/B1.toml", B1_STEP_1, '[[step]]\ndo = "Read the rules first."\nproof = ["ci/pipeline.yml"]\n\n'
                     + B1_STEP_1), ("close", "B1", "--again")], "step 1 of B1 moved to step 2"),
    ("again, with who, after a ticked step was taken out",
     [lambda r: swap(r, "cards/B1.toml", B1_STEP_1, ""), ("close", "B1", "--again", "--by", "author")],
     "step 2 of B1 moved to step 1"),
    ("again, with an empty who", [("close", "B1", "--again", "--by", "")], "keeps who closed"),
    ("again, with an empty date", [("close", "B1", "--again", "--on", "")], "keeps who closed"),
    ("a closing with an empty who", [("step", "B2", "3", "--by", "agent"), ("step", "B2", "4", "--by", "agent"),
                                     ("close", "B2", "--by", "", "--commit", "shelf@1234567")], "would not be written"),
    ("a closing with an empty date", [("step", "B2", "3", "--by", "agent"), ("step", "B2", "4", "--by", "agent"),
                                      ("close", "B2", "--by", "author", "--on", "", "--commit", "shelf@1234567")],
     "would not be written"),
]


@pytest.mark.parametrize("commands, why", [case[1:] for case in REFUSED], ids=[case[0] for case in REFUSED])
def test_what_the_state_does_not_allow_is_refused(project, capsys, commands, why):
    for args in commands[:-1]:
        if callable(args):
            args(project)
        else:
            assert ask(project, capsys, *args)[0] == 0, args
    code, out = ask(project, capsys, *commands[-1])
    assert code == 2 and why in out, out


def test_the_example_keeps_its_ticks_and_its_closing_in_the_state():
    from conftest import EXAMPLE
    assert (EXAMPLE / "state" / "B1.toml").read_text(encoding="utf-8") == B1_STATE
    assert (EXAMPLE / "state" / "B2.toml").read_text(encoding="utf-8") == B2_STATE


def test_a_tick_adds_one_line_to_the_state(project, capsys):
    before = (project / "state" / "B2.toml").read_text(encoding="utf-8").splitlines()
    assert ask(project, capsys, "step", "B2", "3", "--by", "agent", "--on", "2026-11-28")[0] == 0
    after = (project / "state" / "B2.toml").read_text(encoding="utf-8").splitlines()
    assert after == before + ['3 = { on = "2026-11-28", by = "agent", mark = "3bc8d475" }']


def test_a_step_of_a_closed_card_edited_is_settled_by_closing_again(project, capsys):
    """Its proof is read in the commit the closing names, whatever the files say today."""
    swap(project, "state/B1.toml", "3f9c2ab", committed(project))
    (project / "src" / "test_example.py").unlink()
    swap(project, "cards/B1.toml", "Write an example test that passes.", "Write one example test that passes.")
    out = ask(project, capsys, "check")[1]
    assert "cards/B1.toml: step 2: STEP CHANGED" in out and "`close B1 --again`" in out, out
    assert ask(project, capsys, "close", "B1", "--again")[0] == 0
    assert "STEP CHANGED" not in ask(project, capsys, "check")[1]
    tick = state(project, "B1")["done"]["2"]
    assert (tick["on"], tick["by"]) == ("2026-11-17", "agent") and tick["mark"] != "b804a81a"


def test_an_item_edited_after_closing_is_settled_by_closing_again_with_its_date(project, capsys):
    swap(project, "roadmap/base.toml", 'title = "The repository with tests and continuous integration"',
         'title = "The repository with its tests and continuous integration"')
    assert ask(project, capsys, "close", "B1", "--again")[0] == 0
    assert "ITEM CHANGED AFTER CLOSING" not in ask(project, capsys, "check")[1]
    shut = state(project, "B1")["closed"]
    assert (shut["on"], shut["by"], shut["commits"]) == ("2026-11-18", "author", ["shelf@3f9c2ab"])


def test_a_closing_again_with_commits_records_them_in_place_of_the_kept_ones(project, capsys, known):
    assert ask(project, capsys, "close", "B1", "--again", "--commit", "shelf@abcdef1")[0] == 0
    shut = state(project, "B1")["closed"]
    assert (shut["on"], shut["by"], shut["commits"]) == ("2026-11-18", "author", ["shelf@abcdef1"])


def test_watch_looks_at_the_state(project, capsys, monkeypatch):
    naps = []

    def nap(_):
        if not naps:
            put(project, "state/B3.toml", '[done]\n1 = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n')
        naps.append(1)

    monkeypatch.setattr(cli.time, "sleep", nap)
    assert cli.main(["--root", str(project), "watch", "--rounds", "2"]) == 0
    out = capsys.readouterr().out
    assert out.count("the data changed") == 2 and (project / "pages" / "cards" / "B3.md").read_text(
        encoding="utf-8").count("done on 2026-12-01") == 1, out


def test_watch_looks_at_no_name_that_starts_with_a_dot(project):
    """A name that starts with a dot is no data (the `._` copy macOS writes on exFAT or SMB): `watch` never looks at it."""
    for rel in ("roadmap/._base.toml", "cards/._B2.toml", "state/._B2.toml"):
        put(project, rel, "x\n")
    assert [path for path in cli.stamp(project) if Path(path).name.startswith(".")] == []


def test_fmt_is_gone(project, capsys):
    assert ask(project, capsys, "fmt")[0] == 2


def test_a_tick_in_a_card_is_a_finding(project, capsys):
    swap(project, "cards/B3.toml", 'proof_has = ["Accepted document"]\n',
         'proof_has = ["Accepted document"]\ndone = { on = "2026-12-01", by = "agent", proof = ["docs/readers.md"] }\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "cards/B3.toml: step 1: unknown key `done`" in out, out


def test_the_step_mark_reads_every_key_of_a_step():
    assert set(marks.STEP_KEYS) == set(model.STEP)
