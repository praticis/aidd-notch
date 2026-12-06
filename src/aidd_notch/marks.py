"""The marks a card keeps of what it was written against: its item, and each file it tells to read. A mark that no
longer matches says the card is stale. The state keeps marks too: a tick, of what its step said; a closing, of its item.
One that no longer matches says the step or the item changed after it."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def mark(value) -> str:
    """The mark of a piece of data: it changes when the data changes, and not when the file is only laid out again."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]


# What a step says: a tick keeps its mark, so that an edit of any of these after the tick is seen.
STEP_KEYS = ("do", "proof", "proof_has")


def step_mark(step: dict) -> str:
    return mark({key: step[key] for key in STEP_KEYS if key in step})


def text_mark(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:8]


def file_mark(path: Path) -> str:
    return text_mark(path.read_text(encoding="utf-8"))
