"""The marks a card keeps of what it was written against: its item, and each file it tells to read. A mark that no
longer matches says the card is stale. The state keeps marks too: a tick, of what its step said; a closing, of its item.
One that no longer matches says the step or the item changed after it."""
from __future__ import annotations

import hashlib
import json


# What an item has and does not say of itself: its mark is of what it is, not of where it is placed.
PLACED = ("slice",)


def mark(table: dict) -> str:
    """The mark of a piece of data: it changes when what the data says changes, and not when the file is only laid out
    again, nor when an item is only placed elsewhere."""
    said = {key: value for key, value in table.items() if key not in PLACED}
    return hashlib.sha256(json.dumps(said, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]


# What a step says: a tick keeps its mark, so that an edit of any of these after the tick is seen.
STEP_KEYS = ("do", "proof", "proof_has")


def step_mark(step: dict) -> str:
    return mark({key: step[key] for key in STEP_KEYS if key in step})


def text_mark(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:8]
