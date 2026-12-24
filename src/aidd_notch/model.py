"""The shape of the data: what a map, an item, an execution card and an item's state may hold. A finding of this
module is about a file's shape; while there is one, no page is generated."""
from __future__ import annotations

import bisect
import datetime
import re

from aidd_notch.findings import Finding

# A date and a step number in ASCII digits only: `\d` would also take the digits of other scripts.
# A path a card gives is one of the project: never absolute, never up with `..`, never into git's own `.git`, in any
# case of letters and with dots after it, as a disk that does not tell them apart, or Windows, would read it.
PATH = r"(?!/)(?!(?:.*/)?\.\.(?:/|$))(?!(?i:(?:.*/)?\.git\.*(?:/|$)))[\w./-]+"
# A repository's path has one form for each folder, as folders are compared by it: up first, then down, and no part of
# dots only, empty, or git's own.
PART = r"(?!\.+(?:/|$))(?!(?i:\.git\.*)(?:/|$))[\w.-]+"
# An id is capitals and digits in ASCII, in parts that a `-`, a `.` or a `_` joins, from a letter to a digit; it names
# files, so it is no name Windows keeps for a device, which it takes for one before a dot too (`COM1`, `NUL.1`).
FORMS = {"id": r"(?!(?:CON|PRN|AUX|NUL|COM[0-9]|LPT[0-9])(?![A-Z0-9_-]))[A-Z][A-Z0-9]*(?:[._-][A-Z0-9]+)*(?<=[0-9])",
         "name": r"[\w.-]+", "mark": r"[0-9a-f]{8}",
         "path": PATH, "proof": rf"(?:[\w.-]+:)?{PATH}", "repo-path": rf"\.|\.\.(?:/\.\.)*|(?:\.\./)*{PART}(?:/{PART})*",
         "date": r"[0-9]{4}-[0-9]{2}-[0-9]{2}", "commit": r"[\w.-]+@[0-9a-f]{7,40}", "who": r"[a-z][a-z0-9-]{0,31}",
         "number": r"[1-9][0-9]?", "family": r"[a-z0-9][a-z0-9_.-]*", "folder": r"[A-Za-z0-9_-]+(?:/[A-Za-z0-9_-]+)*",
         "language": r"[A-Za-z]{2,3}(?:-[A-Za-z0-9]{1,8})*"}
# what the data calls who verifies an item, and the key of the label a page shows for it
VERIFIERS = {"anyone": "anyone", "author": "the_author"}
# key: (kind, required, form of its text)
MAP = {"title": ("str", True, None), "about": ("str", False, None), "family": ("tables", True, None),
       "left": ("tables", False, None)}
# A family's `file` names its TOML and its page: lowercase ASCII, so that no page is hidden by a dot, and no two differ
# only by their case or their accents, which a disk that does not tell them apart keeps under the old name in git.
FAMILY = {"file": ("str", True, "family"), "title": ("str", True, None), "about": ("str", False, None)}
LEFT = {"id": ("str", True, "id"), "was": ("str", True, None), "went": ("str", True, None)}
ITEM = {"id": ("str", True, "id"), "title": ("str", True, None), "done_when": ("strs", False, None),
        "sketch": ("strs", False, None), "first_step": ("str", False, None), "verified_by": ("str", True, None),
        "verified_why": ("str", False, None), "depends_on": ("strs", True, "id"), "output": ("str", False, None),
        "not_to_do": ("str", False, None), "note": ("str", False, None), "slice": ("str", False, "name")}
CARD = {"item": ("str", True, "id"), "item_mark": ("str", True, "mark"), "executes": ("str", True, None),
        "repos": ("strs", True, "name"), "ordered": ("bool", True, None), "do_not": ("strs", False, None),
        "stop_if": ("strs", False, None), "read": ("tables", False, None), "step": ("tables", True, None)}
READ = {"path": ("str", True, "path"), "mark": ("str", True, "mark")}
# A proof of a repository that is not the root's takes its name before it: `repo:path`.
STEP = {"do": ("str", True, None), "proof": ("strs", True, "proof"), "proof_has": ("strs", False, None)}
# A project's `notch.toml`, at its root, optional: the folders it gives, each relative, in ASCII, no part of it hidden.
NOTCH = {"paths": ("table", False, None), "language": ("str", False, "language"), "labels": ("table", False, None),
         "repo": ("tables", False, None), "slices": ("strs", False, "name")}
# A repository a card may name, and its path from the root: `.` for the root's own, `..` for one around it, `../x` for one
# beside it, `x` for one inside it.
REPO = {"name": ("str", True, "name"), "path": ("str", True, "repo-path")}
PATHS = {key: ("str", False, "folder") for key in ("roadmap", "cards", "state", "pages")}
# The state of an item, in state/<ID>.toml, written only by the tool and holding no sentence: a tick for each step, keyed
# by its number, and the closing. Who is one word, and git keeps the rest of who and when.
STATE = {"done": ("table", False, None), "closed": ("table", False, None)}
TICK = {"on": ("str", True, "date"), "by": ("str", True, "who"), "mark": ("str", True, "mark"),
        "found_ready": ("bool", False, None)}
CLOSING = {"on": ("str", True, "date"), "by": ("str", True, "who"), "item_mark": ("str", True, "mark"),
           "commits": ("strs", True, "commit"), "no_card": ("bool", False, None)}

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


def said(key: str, text: str) -> tuple[str, dict] | None:
    """Why a text cannot be a value, as a code and its parameters; none when it can. Its length is counted in code
    points of the text as written."""
    if any(char in BREAKS for char in text):
        return "text-lines", {}
    if hidden := next((char for char in text if unseen(char)), None):
        return "text-unseen", {"char": f"{ord(hidden):04X}"}
    top = TITLE if key == "title" else TEXT
    return ("text-over-ceiling", {"count": len(text), "ceiling": top}) if len(text) > top else None


def fits(value, kind: str) -> bool:
    kinds = {"str": isinstance(value, str), "bool": isinstance(value, bool), "table": isinstance(value, dict),
             "strs": isinstance(value, list) and all(isinstance(v, str) for v in value),
             "tables": isinstance(value, list) and all(isinstance(v, dict) for v in value)}
    return any(kinds[k] for k in kind.split("|"))


def shape(table: dict, spec: dict, file: str, place: dict) -> list[Finding]:
    """What a table holds against what its kind allows: no key the spec does not name, each key of its kind, and each
    list and each text within its limits."""
    found = [Finding("unknown-key", file, {**place, "key": key}) for key in table if key not in spec]
    for key, (kind, required, form) in spec.items():
        at = {**place, "key": key}
        if key not in table:
            found += [Finding("key-missing", file, at)] if required else []
        elif not fits(table[key], kind):
            found.append(Finding("wrong-kind", file, at, {"kind": kind}))
        else:
            found += counted(key, table[key], file, at) + written(key, table[key], form, file, place)
    return found


def counted(key: str, value, file: str, at: dict) -> list[Finding]:
    """A list against its floor and its ceiling."""
    if not isinstance(value, list):
        return []
    if not value and key in FLOORED:
        return [Finding("list-empty", file, at)]
    top = CEILINGS.get(key, len(value))
    return [Finding("list-over-ceiling", file, at, {"count": len(value), "ceiling": top})] if len(value) > top else []


def day(text: str) -> bool:
    """Whether a text of the form of a date is a day of the calendar: `2026-02-30` has the form and is no day."""
    try:
        datetime.date.fromisoformat(text)
    except ValueError:
        return False
    return True


def written(key: str, value, form: str | None, file: str, place: dict) -> list[Finding]:
    """Each text of a key: not empty, in its form when it goes into a page as it is (an id, a path, a date), and a value
    a page can show. An entry of a list is named by its number."""
    if not fits(value, "str|strs"):
        return []
    texts = [({**place, "key": key}, value)] if isinstance(value, str) else \
        [({**place, "key": key, "entry": str(n)}, one) for n, one in enumerate(value, 1)]
    found = [Finding("text-empty", file, at) for at, text in texts if not text.strip()]
    found += [Finding("out-of-form", file, at, {"form": form, "text": text}) for at, text in texts
              if form and text.strip() and not re.fullmatch(FORMS[form], text)]
    found += [Finding("no-calendar-day", file, at, {"text": text}) for at, text in texts
              if form == "date" and re.fullmatch(FORMS[form], text) and not day(text)]
    return found + [Finding(why[0], file, at, why[1]) for at, text in texts if (why := said(key, text))]
