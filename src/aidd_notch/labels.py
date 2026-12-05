"""The labels: the words of the pages, each with the English the tool writes, and the slots it fills (a count, a date,
or ids joined by the generator's own separators, never a text a person wrote). A project in another language gives
each label in its `notch.toml`; the catalogue is closed: a project names no key of its own."""
from __future__ import annotations

import re

LABELS = {
    # the note above each page
    "generated_from": "Page generated from",
    "the_cards_and_the_state": "the cards and the state",
    "and": "and",
    "do_not_edit": "Do not edit it: change the TOML and run",
    "whoever_ticks": "Whoever executes ticks a step with the command",
    "all_the_toml": "the TOML of the roadmap, the cards and the state",
    "it_is_what": "It is what the command",
    "prints": "prints",
    # the map
    "where_the_work_stands": "Where the work stands",
    "the_families": "The families",
    "items_done": "{n} items, {done} done",
    "what_left": "What left this roadmap",
    # an item, on its family's page
    "done_when": "Done when",
    "sketch": "Sketch",
    "first_step": "First step",
    "verified_by": "Verified by",
    "anyone": "anyone",
    "the_author": "the author",
    "depends_on": "Depends on",
    "nothing": "nothing",
    "output": "Output",
    "not_to_do": "Not to do",
    "note": "Note",
    "state": "State",
    # an item's state, in words
    "done_on": "done on {date}",
    "in_progress": "in progress, {done} of {total} steps",
    "can_start": "can start",
    "waits_for": "waits for {deps}",
    "a_sketch": "a sketch: it has no end yet",
    "card": "card",
    "no_card": "no card",
    # a card's page
    "execution_card": "Execution card",
    "item": "Item",
    "its_family": "its family",
    "executed_by": "Executed by",
    "repositories_touched": "Repositories touched",
    "steps": "Steps",
    "in_order": "in order",
    "in_any_order": "in any order",
    "read_first": "Read first",
    "proof": "Proof",
    "holding": "holding",
    "done_on_by": "done on {date} by",
    "found_ready": "found ready",
    "do_not": "Do not",
    "stop_if": "Stop and tell the author if",
    "closing": "Closing",
    "closed_by": "Closed by",
    "on_date": "on {date}",
    "commits": "commits",
    "open": "Open. Closing is the author's, with one commit per repository touched.",
    # where the work stands
    "done": "Done",
    "in_progress_title": "In progress",
    "none": "none",
    "of_steps": "{done} of {total} steps",
    "next_step": "next step",
    "every_step_done": "every step done: the author has yet to close it",
    "can_start_title": "Can start",
    "with_a_card": "with a card",
    "without_a_card": "without a card",
    "waiting": "Waiting",
    "sketches": "Sketches",
    "no_card_title": "No card",
}
SLOT = re.compile(r"\{([a-z]+)\}")
SLOTS = {key: tuple(SLOT.findall(text)) for key, text in LABELS.items()}


def english(language: str) -> bool:
    """Whether a language tag is English, the tool's own: its primary subtag `en`, in any case (`EN`, `en-GB`)."""
    return language.split("-")[0].lower() == "en"
