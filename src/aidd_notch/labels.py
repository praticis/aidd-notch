"""The labels: the words of the pages, each with the English the tool writes, and the slots it fills (a count, a date,
or ids joined by the generator's own separators, never a text a person wrote). A project in another language gives
each label in its `notch.toml`; the catalogue is closed: a project names no key of its own."""
from __future__ import annotations

import re
import unicodedata

from aidd_notch.model import said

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
    "slice": "Slice",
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


# The ASCII punctuation a label takes: none that Markdown or a page's syntax reads.
ASCII_MARKS = set(",.;:'()?!-")
# The letters and marks of Unicode 15.0's `Default_Ignorable_Code_Point` (DerivedCoreProperties.txt), which `unicodedata`
# does not give: a page shows nothing for them, so a label of them alone would show nothing at all.
IGNORABLE = ((0x034F, 0x034F), (0x115F, 0x1160), (0x17B4, 0x17B5), (0x180B, 0x180D), (0x180F, 0x180F), (0x3164, 0x3164),
             (0xFE00, 0xFE0F), (0xFFA0, 0xFFA0), (0xE0100, 0xE01EF))


def ignorable(char: str) -> bool:
    return any(low <= ord(char) <= high for low, high in IGNORABLE)


def taken(char: str) -> bool:
    """Whether a label may hold a character: a letter of any script, its marks, a digit, a space, the ASCII punctuation
    of `ASCII_MARKS`, and any punctuation that is not ASCII."""
    if char == " " or char in ASCII_MARKS:
        return True
    if char.isascii():
        return char.isalnum()
    kind = unicodedata.category(char)
    return kind[0] in "LMP" or kind == "Nd"


def refused(key: str, text: str) -> tuple[str, dict] | None:
    """Why a text cannot be a key's label, as a code and its parameters; none when it can. The form is read with each
    slot as a letter; and, as a digit, the label must not open as a list would (`{n}. {done}`, filled `5. 1`)."""
    if why := said(key, text):
        return why
    if text != text.strip():
        return "label-spaced", {}
    bare = SLOT.sub("", text)
    if sorted(SLOT.findall(text)) != sorted(SLOTS[key]) or "{" in bare or "}" in bare:
        return "label-slots", {"slots": [f"{{{slot}}}" for slot in SLOTS[key]] or ["none"]}
    return unformed(SLOT.sub("a", text), SLOT.sub("0", text))


def unformed(letter: str, digit: str) -> tuple[str, dict] | None:
    for char in letter:
        if ignorable(char):
            return "label-ignorable", {"char": f"{ord(char):04X}"}
        if not taken(char):
            return "label-character", {"char": char}
    first = letter[0]
    if "  " in letter:
        return "label-spaces", {}
    if not (unicodedata.category(first)[0] == "L" or first == "(" or
            (not first.isascii() and unicodedata.category(first)[0] == "P")):
        return "label-start", {}
    if "www" in letter.lower():
        return "label-www", {}
    return ("label-list", {}) if re.match(r"[0-9]+[.)]", digit) else None
