"""The marks a card keeps of what it was written against: its item, and each file it tells to read. A mark that no
longer matches says the card is stale."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path


def mark(value) -> str:
    """The mark of a piece of data: it changes when the data changes, and not when the file is only laid out again."""
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()[:8]


def file_mark(path: Path) -> str:
    return hashlib.sha256(path.read_text(encoding="utf-8").encode()).hexdigest()[:8]
