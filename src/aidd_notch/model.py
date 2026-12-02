"""The shape of the data: what a map, an item, an execution card and an item's state may hold. A finding of this
module is about a file's shape; while there is one, no page is generated."""
from __future__ import annotations

import bisect
import datetime
import re

# A date and a step number in ASCII digits only: `\d` would also take the digits of other scripts.
FORMS ={"id": r"[A-Z]{1,2}[0-9]+(?:\.[0-9]+)*", "name": r"[\w.-]+", "path": r"[\w./-]+", "mark": r"[0-9a-f]{8}",
         "date": r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "commit": r"[\w.-]+@[0-9a-f]{7,40}", "who": r"[a-z][a-z0-9-]{0,31}",
         "number": r"[1-9][0-9]?"}
# what the data calls who verifies an item, and the words a page shows for it
VERIFIERS = {"anyone": "anyone", "author": "the author"}
# key: (kind, required, form of its text)
MAP = {"title": ("str", True, None), "about": ("str", True, None), "family": ("tables", True, None),
       "left": ("tables", False, None)}
FAMILY = {"file": ("str", True, "name"), "title": ("str", True, None), "about": ("str", True, None)}
LEFT = {"id": ("str", True, "id"), "was": ("str", True, None), "went": ("str", True, None)}
ITEM = {"id": ("str", True, "id"), "title": ("str", True, None), "done_when": ("str|strs", False, None),
        "sketch": ("strs", False, None), "first_step": ("str", False, None), "verified_by": ("str", True, None),
        "verified_why": ("str", False, None), "depends_on": ("strs", True, "id"), "output": ("str", False, None),
        "not_to_do": ("str", False, None), "note": ("str", False, None)}
CARD = {"item": ("str", True, "id"), "item_mark": ("str", True, "mark"), "executes": ("str", True, None),
        "repos": ("strs", True, "name"), "ordered": ("bool", True, None), "do_not": ("strs", False, None),
        "stop_if": ("strs", False, None), "read": ("tables", False, None), "step": ("tables", True, None)}
READ = {"path": ("str", True, "path"), "mark": ("str", True, "mark")}
STEP = {"do": ("str", True, None), "proof": ("strs", True, "path"), "proof_has": ("strs", False, None)}
# The state of an item, in state/<ID>.toml, written only by the tool and holding no sentence: a tick for each step, keyed
# by its number, and the closing. Who is one word, and git keeps the rest of who and when.
STATE = {"done": ("table", False, None), "closed": ("table", False, None)}
TICK = {"on": ("str", True, "date"), "by": ("str", True, "who"), "mark": ("str", True, "mark"),
        "found_ready": ("bool", False, None)}
CLOSING = {"on": ("str", True, "date"), "by": ("str", True, "who"), "item_mark": ("str", True, "mark"),
           "commits": ("strs", True, "commit")}

# A text is one line: a page reader sees a short value, and a value of two lines is how a page hid text before.
BREAKS = "\n\r  "
# The characters of Unicode 15.0's categories Cc, Cf, Zl and Zp, which a page does not show or which change how a line
# reads. Fixed here rather than asked of `unicodedata`, so that every Python refuses the same characters.
UNSEEN = ((0x0000, 0x001F), (0x007F, 0x009F), (0x00AD, 0x00AD), (0x0600, 0x0605), (0x061C, 0x061C), (0x06DD, 0x06DD),
          (0x070F, 0x070F), (0x0890, 0x0891), (0x08E2, 0x08E2), (0x180E, 0x180E), (0x200B, 0x200F), (0x2028, 0x202E),
          (0x2060, 0x2064), (0x2066, 0x206F), (0xFEFF, 0xFEFF), (0xFFF9, 0xFFFB), (0x110BD, 0x110BD), (0x110CD, 0x110CD),
          (0x13430, 0x1343F), (0x1BCA0, 0x1BCA3), (0x1D173, 0x1D17A), (0xE0001, 0xE0001), (0xE0020, 0xE007F))
STARTS = [start for start, _ in UNSEEN]
TITLE, TEXT = 60, 160
# how many entries a list may hold: a list past its ceiling has become prose
CEILINGS = {"done_when": 6, "sketch": 6, "step": 12, "do_not": 5, "stop_if": 5}
# the lists that may not be empty: an empty `proof` would let a step be ticked with nothing proved, and a closing with no
# commit would close an item with nothing to show
FLOORED = ("done_when", "sketch", "step", "proof", "commits")


def unseen(char: str) -> bool:
    at = bisect.bisect_right(STARTS, ord(char)) - 1
    return at >= 0 and ord(char) <= UNSEEN[at][1]


def said(key: str, text: str) -> str | None:
    """Why a text cannot be a value; none when it can. Its length is counted in code points of the text as written."""
    if any(char in BREAKS for char in text):
        return "holds more than one line"
    if hidden := next((char for char in text if unseen(char)), None):
        return f"holds a control or invisible character (U+{ord(hidden):04X})"
    top = TITLE if key == "title" else TEXT
    return f"holds {len(text)} characters, over {top}" if len(text) > top else None


def fits(value, kind: str) -> bool:
    kinds = {"str": isinstance(value, str), "bool": isinstance(value, bool), "table": isinstance(value, dict),
             "strs": isinstance(value, list) and all(isinstance(v, str) for v in value),
             "tables": isinstance(value, list) and all(isinstance(v, dict) for v in value)}
    return any(kinds[k] for k in kind.split("|"))


def shape(table: dict, spec: dict, where: str) -> list[str]:
    """What a table holds against what its kind allows: no key the spec does not name, each key of its kind, and each
    list and each text within its limits."""
    found = [f"{where}: unknown key `{key}`" for key in table if key not in spec]
    for key, (kind, required, form) in spec.items():
        if key not in table:
            found += [f"{where}: `{key}` is missing"] if required else []
        elif not fits(table[key], kind):
            found.append(f"{where}: `{key}` is not of the expected kind ({kind})")
        else:
            found += counted(key, table[key], where) + written(key, table[key], form, where)
    return found


def counted(key: str, value, where: str) -> list[str]:
    """A list against its floor and its ceiling."""
    if not isinstance(value, list):
        return []
    if not value and key in FLOORED:
        return [f"{where}: `{key}` is empty"]
    top = CEILINGS.get(key, len(value))
    return [f"{where}: `{key}`: holds {len(value)} entries, over {top}"] if len(value) > top else []


def day(text: str) -> bool:
    """Whether a text of the form of a date is a day of the calendar: `2026-02-30` has the form and is no day."""
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def written(key: str, value, form: str | None, where: str) -> list[str]:
    """Each text of a key: not empty, in its form when it goes into a page as it is (an id, a path, a date), and a value
    a page can show. An entry of a list is named by its number."""
    if not fits(value, "str|strs"):
        return []
    texts = [(f"`{key}`", value)] if isinstance(value, str) else [(f"`{key}`, {n}", one) for n, one in enumerate(value, 1)]
    found = [f"{where}: `{key}` is empty" for _, text in texts if not text.strip()]
    found += [f"{where}: `{key}` does not have the form of {form}: {text!r}" for _, text in texts
              if form and text.strip() and not re.fullmatch(FORMS[form], text)]
    found += [f"{where}: `{key}` is no day of the calendar: {text!r}" for _, text in texts
              if form == "date" and re.fullmatch(FORMS[form], text) and not day(text)]
    return found + [f"{where}: {label}: {why}" for label, text in texts if (why := said(key, text))]
