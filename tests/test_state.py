"""The state of the work in `state/<ID>.toml`, written only by the tool: its shape, the one form it is written in, the
commands that write it, and the rules that compare it with the card and the item. The new names of the package are
read inside each test, so that a name not written yet fails its own tests and not the whole run."""
import re
import tomllib

import pytest
from conftest import swap

from aidd_notch import cli, marks, model, store

B1_STATE = """[done]
1 = { on = "2026-11-17", by = "agent", mark = "30db07ba" }
2 = { on = "2026-11-17", by = "agent", mark = "b804a81a" }

[closed]
on = "2026-11-18"
by = "author"
item_mark = "92fe2830"
commits = ["shelf@3f9c2ab"]
"""
B2_STATE = """[done]
1 = { on = "2026-11-24", by = "agent", mark = "c7149ee2" }
2 = { on = "2026-11-25", by = "agent", mark = "f8017ece" }
"""
B3_FIRST = '[[step]]\ndo = "Ask the author which document identifies a reader'


def ask(root, capsys, *args):
    """The command line on the project: its exit code and all it printed, a refusal included."""
    try:
        code = cli.main(["--root", str(root), *args])
    except SystemExit as stop:
        code = stop.code
    said = capsys.readouterr()
    return code, said.out + said.err


def put(root, rel, text):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8", newline="\n")


def state(root, name):
    path = root / "state" / f"{name}.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def cards(root):
    return {p.name: p.read_bytes() for p in sorted((root / "cards").glob("*.toml"))}


def written(root):
    """Every card and every state file, as bytes: what a refused command must leave as it found."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for folder in ("cards", "state")
            for p in sorted((root / folder).glob("*.toml"))}


# The shape: green from step 2 of the card.

def test_the_state_holds_its_keys_and_no_other():
    assert set(model.STATE) == {"done", "closed"}
    assert set(model.TICK) == {"on", "by", "mark", "found_ready"}
    assert set(model.CLOSING) == {"on", "by", "item_mark", "commits"}


def test_who_is_one_lowercase_word():
    who = model.FORMS["who"]
    assert all(re.fullmatch(who, good) for good in ("agent", "author", "a-reviewer2"))
    assert not any(re.fullmatch(who, bad) for bad in ("an agent", "_x_", "Agent", "agent, session 2", "a" * 33))


def test_a_date_and_a_step_number_are_written_in_ascii_digits():
    assert re.fullmatch(model.FORMS["date"], "2026-12-01")
    assert not re.fullmatch(model.FORMS["date"], "٢٠٢٦-١٢-٠١")
    assert all(re.fullmatch(model.FORMS["number"], n) for n in ("1", "9", "12"))
    assert not any(re.fullmatch(model.FORMS["number"], n) for n in ("0", "01", "1_0", "٣"))


# The mark of a step: green from step 3.

def test_a_step_mark_follows_its_three_fields_only():
    step = {"do": "Write it.", "proof": ["a.py"], "proof_has": ["def a"]}
    assert marks.step_mark(step) == marks.mark(step)
    assert marks.step_mark(step | {"done": {"on": "2026-12-01"}}) == marks.step_mark(step)
    assert marks.step_mark(step | {"do": "Write it again."}) != marks.step_mark(step)
    assert marks.step_mark({"do": "Write it.", "proof": ["a.py"]}) != marks.step_mark(step)


# Reading and writing: green from step 4.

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


# The commands: green from step 5.

def test_the_tool_never_writes_a_card(project, capsys):
    before = cards(project)
    for args in (("step", "B2", "3", "--by", "agent"), ("step", "B2", "4", "--by", "agent"),
                 ("close", "B2", "--by", "author", "--commit", "shelf@1234567"), ("close", "B2", "--again"),
                 ("step", "B3", "2", "--by", "agent"), ("step", "B3", "2", "--again", "--by", "author")):
        assert ask(project, capsys, *args)[0] == 0, args
    assert cards(project) == before
    assert state(project, "B2")["closed"]["commits"] == ["shelf@1234567"]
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
        assert ask(project, capsys, *args)[0] == 0, args
    code, out = ask(project, capsys, *commands[-1])
    assert code == 2 and why in out, out


B1_STEP_1 = ('[[step]]\ndo = "Create the `src/` folder and the pipeline that runs the tests on every push."\n'
             'proof = ["ci/pipeline.yml"]\nproof_has = ["pytest"]\n\n')
B2_STEP_1 = ('[[step]]\ndo = "Model the book: title, author, shelf number and whether it is on the shelf."\n'
             'proof = ["src/books/model.py"]\nproof_has = ["class Book"]\n\n')
SHIFTED = [
    ("a step again, after a ticked step before it was taken out", "cards/B2.toml", B2_STEP_1,
     ("step", "B2", "1", "--again", "--by", "agent"), "step 2 of B2 moved to step 1"),
    ("a closing again, after a ticked step was taken out", "cards/B1.toml", B1_STEP_1,
     ("close", "B1", "--again"), "step 2 of B1 moved to step 1"),
]


@pytest.mark.parametrize("rel, gone, args, why", [case[1:] for case in SHIFTED], ids=[case[0] for case in SHIFTED])
def test_a_ticked_step_taken_out_shifts_the_ticks_after_it_and_is_not_ticked_again(project, capsys, rel, gone, args,
                                                                                   why):
    swap(project, rel, gone, "")
    before = written(project)
    code, out = ask(project, capsys, *args)
    assert code == 2 and why in out, out
    assert written(project) == before
    out = ask(project, capsys, "check")[1]
    assert "step 1: STEP CHANGED: it was edited after its tick, or it took the place of a ticked step taken out" in out


def test_a_closing_again_keeps_a_record_of_a_step_the_card_does_not_have(project, capsys):
    put(project, "state/B1.toml", B1_STATE.replace('\n\n[closed]',
                                                   '\n3 = { on = "2026-11-17", by = "agent", mark = "00000000" }\n\n[closed]'))
    assert ask(project, capsys, "close", "B1", "--again")[0] == 0
    assert state(project, "B1")["done"]["3"]["mark"] == "00000000"
    assert "state/B1.toml: done 3: the card has no step 3" in ask(project, capsys, "check")[1]


def test_a_record_past_the_last_step_that_fits_another_step_says_where(project, capsys):
    swap(project, "cards/B1.toml", B1_STEP_1, "")
    out = ask(project, capsys, "check")[1]
    assert "state/B1.toml: done 2: the card has no step 2; its tick fits step 1 now" in out, out


def test_a_closing_on_open_steps_is_a_finding(project, capsys):
    put(project, "state/B3.toml", '[done]\n1 = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n\n[closed]\n'
                                  'on = "2026-12-01"\nby = "author"\nitem_mark = "6b14745d"\ncommits = ["shelf@1234567"]\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "cards/B3.toml: closed with an open step" in out, out


# The rules: green from step 6.

def test_a_step_edited_after_its_tick_is_found_and_ticked_again(project, capsys):
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    swap(project, "cards/B3.toml", "which document identifies a reader", "which documents identify a reader")
    assert "cards/B3.toml: step 1: STEP CHANGED" in ask(project, capsys, "check")[1]
    assert ask(project, capsys, "step", "B3", "1", "--again", "--by", "agent")[0] == 0
    assert "STEP CHANGED" not in ask(project, capsys, "check")[1]


def test_a_step_inserted_before_a_ticked_one_is_a_move_and_not_ticked_again(project, capsys):
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    swap(project, "cards/B3.toml", B3_FIRST, '[[step]]\ndo = "Read the rules first."\nproof = ["docs/architecture.md"]\n\n'
                                             + B3_FIRST)
    code, out = ask(project, capsys, "check")
    assert "cards/B3.toml: step 1: STEP MOVED" in out and "STEP CHANGED" not in out, out
    code, out = ask(project, capsys, "step", "B3", "1", "--again", "--by", "agent")
    assert code == 2 and "moved" in out, out


def test_an_item_edited_after_closing_is_found_at_its_closing_and_not_as_a_stale_card(project, capsys):
    swap(project, "roadmap/base.toml", 'title = "The repository with tests and continuous integration"',
         'title = "The repository with its tests and continuous integration"')
    assert ask(project, capsys, "render")[0] == 0
    out = ask(project, capsys, "check")[1]
    assert "B1: ITEM CHANGED AFTER CLOSING" in out and "cards/B1.toml: STALE CARD" not in out, out


STRAYS = [
    ("an item that does not exist", "state/Z9.toml", "state/Z9.toml: is the state of an item that does not exist"),
    ("an item with no card", "state/B4.toml", "state/B4.toml: is the state of an item with no card"),
]


@pytest.mark.parametrize("rel, finding", [case[1:] for case in STRAYS], ids=[case[0] for case in STRAYS])
def test_a_state_with_no_item_or_no_card_is_a_finding(project, capsys, rel, finding):
    put(project, rel, '[done]\n1 = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and finding in out, out


def test_a_record_of_a_step_the_card_does_not_have_is_a_finding(project, capsys):
    put(project, "state/B3.toml", '[done]\n9 = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "state/B3.toml: done 9: the card has no step 9" in out, out


UNREADY = [
    ("a tick", "B2", B2_STATE, ("step", "B2", "3", "--by", "agent", "--on", "2026-11-28"),
     B2_STATE + '3 = { on = "2026-11-28", by = "agent", mark = "3bc8d475" }\n'),
    ("a closing again", "B1", B1_STATE, ("close", "B1", "--again"), B1_STATE),
]


@pytest.mark.parametrize("name, kept, args, after", [case[1:] for case in UNREADY], ids=[case[0] for case in UNREADY])
def test_a_found_ready_that_is_false_is_out_of_form_and_written_again_without_it(project, capsys, name, kept, args,
                                                                                 after):
    put(project, f"state/{name}.toml", kept.replace('mark = "', 'found_ready = false, mark = "', 1))
    assert f"state/{name}.toml: is not in the form the tool writes it in" in ask(project, capsys, "check")[1]
    code, out = ask(project, capsys, *args)
    assert code == 0, out
    assert (project / "state" / f"{name}.toml").read_text(encoding="utf-8") == after


def test_a_state_not_in_the_tool_form_is_a_finding(project, capsys):
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    put(project, "state/B3.toml", '[done]\n"1" = {on="' + state(project, "B3")["done"]["1"]["on"]
        + '", by="agent", mark="d91954a3"}\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "state/B3.toml: is not in the form the tool writes it in" in out, out


# The example in the state, and the card written only by people: green from step 7.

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
    swap(project, "cards/B1.toml", "Write an example test that passes.", "Write one example test that passes.")
    assert "cards/B1.toml: step 2: STEP CHANGED" in ask(project, capsys, "check")[1]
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


def test_fmt_is_gone(project, capsys):
    assert ask(project, capsys, "fmt")[0] == 2


# A card holds no state: green from step 8.

def test_a_tick_in_a_card_is_a_finding(project, capsys):
    swap(project, "cards/B3.toml", 'proof_has = ["Accepted document"]\n',
         'proof_has = ["Accepted document"]\ndone = { on = "2026-12-01", by = "agent", proof = ["docs/readers.md"] }\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "cards/B3.toml: step 1: unknown key `done`" in out, out


def test_the_step_mark_reads_every_key_of_a_step():
    assert set(marks.STEP_KEYS) == set(model.STEP)
