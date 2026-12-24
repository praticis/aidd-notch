"""The rules that compare the state with the card and the item: a tick against what its step says now, a step moved or
taken out, a closing against the item, and a state file against its item, its card and the one form the tool writes."""
import pytest
from conftest import B1_STATE, B1_STEP_1, B2_STATE, B2_STEP_1, ask, proven, put, state, swap, written

B3_FIRST = '[[step]]\ndo = "Ask the author which document identifies a reader'


@pytest.fixture
def project(project):
    """The example's copy, with the steps these tests tick proven first."""
    return proven(project)




def test_a_step_edited_after_its_tick_is_found_and_ticked_again_with_what_is_given_now(project, capsys):
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent", "--on", "2026-11-01", "--found-ready")[0] == 0
    assert state(project, "B3")["done"]["1"] == {"on": "2026-11-01", "by": "agent", "mark": "d91954a3",
                                                 "found_ready": True}
    swap(project, "cards/B3.toml", "which document identifies a reader", "which documents identify a reader")
    out = ask(project, capsys, "check")[1]
    assert "cards/B3.toml: step 1: STEP CHANGED" in out and "`step B3 N --again`" in out, out
    assert ask(project, capsys, "step", "B3", "1", "--again", "--by", "author", "--on", "2026-11-02")[0] == 0
    assert "STEP CHANGED" not in ask(project, capsys, "check")[1]
    tick = state(project, "B3")["done"]["1"]
    assert tick == {"on": "2026-11-02", "by": "author", "mark": tick["mark"]} and tick["mark"] != "d91954a3"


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
    assert "state/B1.toml: B1: ITEM CHANGED AFTER CLOSING" in out and "cards/B1.toml: STALE CARD" not in out, out


READ_STALE = '\n[[read]]\npath = "docs/architecture.md"\nmark = "00000000"\n'
B1_STOP = 'stop_if = [\n  "the repository already has a pipeline you did not write",\n]\n'


def test_a_closed_item_is_not_compared_with_what_its_card_tells_to_read(project, capsys):
    swap(project, "cards/B1.toml", B1_STOP, B1_STOP + READ_STALE)
    swap(project, "cards/B3.toml", 'mark = "155399d9"', 'mark = "00000000"')
    out = ask(project, capsys, "check")[1]
    assert "cards/B3.toml: CONTEXT CHANGED" in out and "cards/B1.toml: CONTEXT CHANGED" not in out, out


def test_a_step_ticked_out_of_order_is_a_finding(project, capsys):
    put(project, "state/B2.toml", B2_STATE + '4 = { on = "2026-11-28", by = "agent", mark = "9ef714f0" }\n')
    assert "cards/B2.toml: step 4 ticked before step 3" in ask(project, capsys, "check")[1]


def test_an_item_started_before_what_it_depends_on_closed_is_a_finding(project, capsys):
    put(project, "state/B1.toml", B1_STATE.split("\n\n[closed]")[0] + "\n")
    assert "cards/B2.toml: started before B1 closed" in ask(project, capsys, "check")[1]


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


READY = [
    ("a tick", "B2", B2_STATE, ("step", "B2", "3", "--by", "agent", "--on", "2026-11-28"),
     '3 = { on = "2026-11-28", by = "agent", mark = "3bc8d475" }\n'),
    ("a closing again", "B1", B1_STATE, ("close", "B1", "--again"), ""),
]


@pytest.mark.parametrize("name, kept, args, added", [case[1:] for case in READY], ids=[case[0] for case in READY])
def test_a_found_ready_that_is_true_is_kept_as_it_is(project, capsys, name, kept, args, added):
    ready = kept.replace('" }\n', '", found_ready = true }\n', 1)
    put(project, f"state/{name}.toml", ready)
    assert f"state/{name}.toml: is not in the form" not in ask(project, capsys, "check")[1]
    code, out = ask(project, capsys, *args)
    assert code == 0, out
    text = (project / "state" / f"{name}.toml").read_text(encoding="utf-8")
    assert text == (ready + added if added else ready)


def test_a_state_not_in_the_tool_form_is_a_finding(project, capsys):
    assert ask(project, capsys, "step", "B3", "1", "--by", "agent")[0] == 0
    put(project, "state/B3.toml", '[done]\n"1" = {on="' + state(project, "B3")["done"]["1"]["on"]
        + '", by="agent", mark="d91954a3"}\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "state/B3.toml: is not in the form the tool writes it in" in out, out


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
    assert ("step 1: STEP CHANGED: it was edited after its tick, or it took the place of a ticked step taken out; first "
            "put back the steps out of place") in out, out


def test_a_closing_again_over_a_record_of_a_step_the_card_does_not_have_is_refused(project, capsys):
    kept = B1_STATE.replace('\n\n[closed]', '\n3 = { on = "2026-11-17", by = "agent", mark = "00000000" }\n\n[closed]')
    put(project, "state/B1.toml", kept)
    code, out = ask(project, capsys, "close", "B1", "--again")
    assert code == 2 and "state/B1.toml: done 3: the card has no step 3" in out, out
    assert (project / "state" / "B1.toml").read_text(encoding="utf-8") == kept
    assert "state/B1.toml: done 3: the card has no step 3" in ask(project, capsys, "check")[1]


def test_a_record_past_the_last_step_that_fits_another_step_says_where(project, capsys):
    swap(project, "cards/B1.toml", B1_STEP_1, "")
    out = ask(project, capsys, "check")[1]
    assert "state/B1.toml: done 2: the card has no step 2; its tick fits step 1 now" in out, out


@pytest.mark.parametrize("rel, line, key", [
    ("cards/B1.toml", 'proof = ["ci/pipeline.yml"]', "step 1: `proof`"), ("cards/B1.toml", "do = ", "step 1: `do`"),
    ("state/B1.toml", "commits = ", "closed: `commits`")], ids=["a proof", "what to do", "the commits"])
def test_a_step_and_a_closing_lack_no_key(project, capsys, rel, line, key):
    text = (project / rel).read_text(encoding="utf-8")
    at = text.index(line)
    put(project, rel, text[:at] + text[text.index("\n", at) + 1:])
    code, out = ask(project, capsys, "check")
    assert code == 1 and out.endswith(f"\n1 finding(s):\n- {rel}: {key} is missing\n"), out


def test_a_closing_on_open_steps_is_a_finding(project, capsys):
    put(project, "state/B3.toml", '[done]\n1 = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n\n[closed]\n'
                                  'on = "2026-12-01"\nby = "author"\nitem_mark = "f1d2bf2a"\ncommits = ["shelf@1234567"]\n')
    code, out = ask(project, capsys, "check")
    assert code == 1 and "cards/B3.toml: closed with an open step" in out, out
