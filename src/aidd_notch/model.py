"""The shape of the data: what a map, an item and an execution card may hold. A finding of this module is about a
file's shape; while there is one, no page is generated."""
from __future__ import annotations

import re

FORMS = {"id": r"[A-Z]{1,2}[0-9]+(?:\.[0-9]+)*", "name": r"[\w.-]+", "path": r"[\w./-]+", "mark": r"[0-9a-f]{8}",
         "date": r"\d{4}-\d{2}-\d{2}", "commit": r"[\w.-]+@[0-9a-f]{7,40}"}
# what the data calls who verifies an item, and the words a page shows for it
VERIFIERS = {"anyone": "anyone", "author": "the author"}
# key: (kind, required, form of its text)
MAP = {"title": ("str", True, None), "about": ("str", True, None), "family": ("tables", True, None),
       "left": ("tables", False, None)}
FAMILY = {"file": ("str", True, "name"), "title": ("str", True, None), "about": ("str", True, None)}
LEFT = {"id": ("str", True, "id"), "was": ("str", True, None), "went": ("str", True, None)}
ITEM = {"id": ("str", True, "id"), "title": ("str", True, None), "done_when": ("str|strs", False, None),
        "sketch": ("str", False, None), "first_step": ("str", False, None), "verified_by": ("str", True, None),
        "verified_why": ("str", False, None), "depends_on": ("strs", True, "id"), "output": ("str", False, None),
        "not_to_do": ("str", False, None)}
CARD = {"item": ("str", True, "id"), "item_mark": ("str", True, "mark"), "executes": ("str", True, None),
        "repos": ("strs", True, "name"), "ordered": ("bool", True, None), "do_not": ("strs", False, None),
        "stop_if": ("strs", False, None), "read": ("tables", False, None), "step": ("tables", True, None),
        "closed": ("table", False, None)}
READ = {"path": ("str", True, "path"), "mark": ("str", True, "mark")}
STEP = {"do": ("str", True, None), "proof": ("strs", True, "path"), "proof_has": ("strs", False, None),
        "done": ("table", False, None)}
DONE = {"on": ("str", True, "date"), "by": ("str", True, None), "proof": ("strs", True, "path"),
        "found_ready": ("bool", False, None)}
CLOSED = {"on": ("str", True, "date"), "by": ("str", True, None), "commits": ("strs", True, "commit")}


def fits(value, kind: str) -> bool:
    kinds = {"str": isinstance(value, str), "bool": isinstance(value, bool), "table": isinstance(value, dict),
             "strs": isinstance(value, list) and all(isinstance(v, str) for v in value),
             "tables": isinstance(value, list) and all(isinstance(v, dict) for v in value)}
    return any(kinds[k] for k in kind.split("|"))


def shape(table: dict, spec: dict, where: str) -> list[str]:
    """What a table holds against what its kind allows: no key the spec does not name, each key of its kind, no empty
    text, and a text that goes into a page as it is (an id, a path, a date) in its form."""
    found = [f"{where}: unknown key `{key}`" for key in table if key not in spec]
    for key, (kind, required, form) in spec.items():
        if key not in table:
            found += [f"{where}: `{key}` is missing"] if required else []
        elif not fits(table[key], kind):
            found.append(f"{where}: `{key}` is not of the expected kind ({kind})")
        elif fits(table[key], "str|strs"):
            texts = [table[key]] if isinstance(table[key], str) else table[key]
            found += [f"{where}: `{key}` is empty" for text in texts if not text.strip()]
            found += [f"{where}: `{key}` does not have the form of {form}: {text!r}" for text in texts
                      if form and text.strip() and not re.fullmatch(FORMS[form], text)]
    return found
