"""Each kind of finding `check` gives, planted in a copy of the example one at a time, with the exact lines it gives: what
a finding must keep, letter for letter, whatever carries it to the edge. A case is (id, edit, rendered, lines): with
`rendered`, the pages are written again after the edit, as whoever edits the data does. A line ending in `…` is a
prefix, for a text a library writes."""
import datetime
import json
import os
import re

from conftest import B1_STEP_1, B2_STATE, B2_STEP_1, put, swap

from aidd_notch import model
from aidd_notch.pages import V

B4_DEPENDS = 'depends_on = ["B2", "B3"]'
B4_NOTE = 'note = "until this item is done, the desk lends on paper slips"'
B5_TITLE = 'title = "Search by title and by author"'
E1_DONE = ('done_when = ["on a clean machine, `./install.sh` leaves Shelf answering at `localhost:8080`, and running the '
           'command again erases no data"]')
E2_DONE = ('done_when = [\n  "the tag `v0.1.0` is on the commit the install was rehearsed on",\n'
           '  "`CHANGELOG.md` says what the version brings and what it does not bring yet",\n]')
E3_DEPENDS = 'verified_why = "the answer depends on a talk with the library"\ndepends_on = ["B4"]'
B1_TICKS = ('[done]\n1 = { on = "2026-11-17", by = "agent", mark = "30db07ba" }\n'
            '2 = { on = "2026-11-17", by = "agent", mark = "b804a81a" }\n')
B3_TICK = '[done]\n1 = { on = "2026-12-01", by = "agent", mark = "d91954a3" }\n'
CARD = 'executes = "x"\nrepos = ["shelf"]\nordered = true\n\n[[step]]\ndo = "x"\nproof = ["docs/x.md"]\n'
NOTED = "pages/roadmap/base.md: roadmap/base.toml: B4: note: "
UNSAID = ("is not one paragraph of text: the page would draw it as something else (a list, a heading, a table, a "
          "block of code) or hide it")


def edit(rel, old, new):
    return lambda root: swap(root, rel, old, new)


def plant(rel, text):
    return lambda root: put(root, rel, text)


def gone(rel):
    return lambda root: (root / rel).unlink()


def noted(text):
    return edit("roadmap/base.toml", B4_NOTE, f"note = {text}")


SHAPE = [
    ("an unknown key", edit("roadmap/base.toml", B4_DEPENDS, B4_DEPENDS.replace("depends_on", "depend_on")),
     ["roadmap/base.toml: B4: unknown key `depend_on`", "roadmap/base.toml: B4: `depends_on` is missing"]),
    ("a key missing", edit("roadmap/base.toml", B5_TITLE + "\n", ""), ["roadmap/base.toml: B5: `title` is missing"]),
    ("a key of another kind", edit("roadmap/base.toml", B4_DEPENDS, 'depends_on = "B2"'),
     ["roadmap/base.toml: B4: `depends_on` is not of the expected kind (strs)"]),
    ("a list empty", edit("roadmap/delivery.toml", E1_DONE, "done_when = []"),
     ["roadmap/delivery.toml: E1: `done_when` is empty"]),
    ("a list over its ceiling", edit("roadmap/delivery.toml", E2_DONE, 'done_when = ["a", "b", "c", "d", "e", "f", "g"]'),
     ["roadmap/delivery.toml: E2: `done_when`: holds 7 entries, over 6"]),
    ("a text empty", edit("roadmap/base.toml", B4_NOTE, 'note = ""'), ["roadmap/base.toml: B4: `note` is empty"]),
    ("a text out of its form", edit("roadmap/base.toml", B4_DEPENDS, 'depends_on = ["b2", "B3"]'),
     ["roadmap/base.toml: B4: `depends_on` does not have the form of id: 'b2'"]),
    ("a date off the calendar", plant("state/B3.toml", B3_TICK.replace("2026-12-01", "2026-02-30")),
     ["state/B3.toml: done 1: `on` is no day of the calendar: '2026-02-30'"]),
    ("a text of two lines", edit("roadmap/base.toml", B5_TITLE, 'title = "Search by title\\nand by author"'),
     ["roadmap/base.toml: B5: `title`: holds more than one line"]),
    ("a text with an invisible character", edit("roadmap/base.toml", B5_TITLE, 'title = "Search by\\u200btitle"'),
     ["roadmap/base.toml: B5: `title`: holds a control or invisible character (U+200B)"]),
    ("a text over its ceiling", edit("roadmap/base.toml", B5_TITLE, f'title = "{"x" * 61}"'),
     ["roadmap/base.toml: B5: `title`: holds 61 characters, over 60"]),
    ("a family's file missing", gone("roadmap/delivery.toml"), ["roadmap/delivery.toml: the file does not exist"]),
    ("a file that is no TOML", plant("roadmap/delivery.toml", "not TOML [\n"), ["roadmap/delivery.toml: is not valid TOML: …"]),
    ("an item twice", edit("roadmap/delivery.toml", 'id = "E2"', 'id = "E1"'),
     ["roadmap/delivery.toml: E1 is an item twice (first in roadmap/delivery.toml)"]),
    ("a card named for another item", edit("cards/B3.toml", 'item = "B3"', 'item = "B2"'),
     ["cards/B3.toml: the file is named B3 and the card says it is for item B2"]),
    ("a tick that is no step number", plant("state/B3.toml", B3_TICK.replace("\n1 =", "\nx =")),
     ["state/B3.toml: done: `x` is not a step number"]),
    ("a tick that is no table", plant("state/B3.toml", '[done]\n1 = "x"\n'), ["state/B3.toml: done 1: is not a table"]),
]

RULES = [
    ("both ends", edit("roadmap/base.toml", "sketch = [\"it is not decided", "done_when = [\"x\"]\nsketch = [\"it is not decided"),
     ["roadmap/base.toml: B5: has `done_when` and `sketch`: it is one or the other"]),
    ("no end", edit("roadmap/delivery.toml", E1_DONE + "\n", ""),
     ["roadmap/delivery.toml: E1: has neither `done_when` nor `sketch`"]),
    ("a sketch with no first step",
     edit("roadmap/base.toml", 'first_step = "ten real searches from the desk, each with the book it should find"\n', ""),
     ["roadmap/base.toml: B5: `sketch` and `first_step` go together: a sketch says what is missing and the first step"]),
    ("an unknown verifier", edit("roadmap/base.toml", f'verified_by = "anyone"\n{B4_DEPENDS}', f'verified_by = "someone"\n{B4_DEPENDS}'),
     ["roadmap/base.toml: B4: `verified_by` is one of: anyone, author"]),
    ("the author's why missing", edit("roadmap/delivery.toml", "verified_why = \"the tag is the author's\"\n", ""),
     ["roadmap/delivery.toml: E2: when the author verifies, `verified_why` says why"]),
    ("an item that left", edit("roadmap/map.toml", 'id = "X1"', 'id = "B5"'),
     ["roadmap/base.toml: B5: is listed as having left the roadmap and is still an item"]),
    ("a dependency that left", edit("roadmap/delivery.toml", E3_DEPENDS, E3_DEPENDS.replace("B4", "X1")),
     ["roadmap/delivery.toml: E3: depends on X1, which left the roadmap"]),
    ("a dependency that is no item", edit("roadmap/delivery.toml", E3_DEPENDS, E3_DEPENDS.replace("B4", "B9")),
     ["roadmap/delivery.toml: E3: depends on B9, which is no item"]),
    ("a cycle", edit("roadmap/delivery.toml", E3_DEPENDS, E3_DEPENDS.replace("B4", "E3")), ["a cycle of dependencies: E3 → E3"]),
    ("a card of no item", plant("cards/B9.toml", 'item = "B9"\nitem_mark = "00000000"\n' + CARD),
     ["cards/B9.toml: is the card of an item that does not exist"]),
    ("a card of a sketch", plant("cards/B5.toml", 'item = "B5"\nitem_mark = "bcfb5256"\n' + CARD),
     ["cards/B5.toml: the item is a sketch: a card comes only after it has `done_when`"]),
    ("a card started before its dependency closed", plant("state/B1.toml", B1_TICKS),
     ["cards/B2.toml: started before B1 closed"]),
    ("a stale card", edit("cards/B2.toml", 'item_mark = "a7d58aea"', 'item_mark = "00000000"'),
     ["cards/B2.toml: STALE CARD: item B2 changed since the card was written (mark 00000000, now a7d58aea); reread the "
      "card against the item and update the mark"]),
    ("a closing on an open step", plant("state/B3.toml", B3_TICK + '\n[closed]\non = "2026-12-01"\nby = "author"\n'
                                                                   'item_mark = "f1d2bf2a"\ncommits = ["shelf@1234567"]\n'),
     ["cards/B3.toml: closed with an open step"]),
    ("an item changed after its closing", edit("state/B1.toml", 'item_mark = "92fe2830"', 'item_mark = "00000000"'),
     ["state/B1.toml: B1: ITEM CHANGED AFTER CLOSING (mark 00000000, now 92fe2830); reread the closing against the item "
      "and record it with `close B1 --again`"]),
    ("a step moved", edit("cards/B2.toml", B2_STEP_1,
                          '[[step]]\ndo = "Read the rules first."\nproof = ["src/books/model.py"]\n\n' + B2_STEP_1),
     ["cards/B2.toml: step 1: STEP MOVED: its tick fits step 2 now; a ticked step keeps its place",
      "cards/B2.toml: step 2: STEP MOVED: its tick fits step 3 now; a ticked step keeps its place"]),
    ("a step changed", edit("cards/B2.toml", "title, author, shelf number and whether it is on the shelf.", "title and author."),
     ["cards/B2.toml: step 1: STEP CHANGED: it was edited after its tick, or it took the place of a ticked step taken "
      "out; tick it again with `step B2 N --again`, or put that step back"]),
    ("a state out of its form", edit("state/B2.toml", "1 = { on", "1 = {on"),
     ["state/B2.toml: is not in the form the tool writes it in"]),
    ("a state with no card", plant("state/B4.toml", B3_TICK), ["state/B4.toml: is the state of an item with no card"]),
    ("a state of no item", plant("state/B9.toml", B3_TICK), ["state/B9.toml: is the state of an item that does not exist"]),
    ("a tick past the last step", plant("state/B2.toml", B2_STATE + '9 = { on = "2026-11-26", by = "agent", mark = "d91954a3" }\n'),
     ["state/B2.toml: done 9: the card has no step 9"]),
    ("a file to read missing", edit("cards/B2.toml", 'path = "docs/architecture.md"', 'path = "docs/missing.md"'),
     ["cards/B2.toml: tells to read docs/missing.md, which does not exist"]),
    ("a file to read changed", edit("cards/B2.toml", 'mark = "155399d9"', 'mark = "00000000"'),
     ["cards/B2.toml: CONTEXT CHANGED: docs/architecture.md changed since the card was written (mark 00000000, now "
      "155399d9); reread the card against the new text and update the mark"]),
    ("a step taken out under a tick that fits another", edit("cards/B1.toml", B1_STEP_1, ""),
     ["cards/B1.toml: step 1: STEP CHANGED: it was edited after its tick, or it took the place of a ticked step taken "
      "out; first put back the steps out of place: `close B1 --again` is refused while a tick fits another step",
      "state/B1.toml: done 2: the card has no step 2; its tick fits step 1 now"]),
    ("a tick out of order", plant("state/B2.toml", '[done]\n2 = { on = "2026-11-25", by = "agent", mark = "f8017ece" }\n'),
     ["cards/B2.toml: step 2 ticked before step 1"]),
    ("a proof missing", gone("src/books/model.py"),
     ["cards/B2.toml: step 1: the proof src/books/model.py does not exist", "cards/B2.toml: step 1: no proof holds `class Book`"]),
    ("a proof without its term", edit("src/books/model.py", "class Book", "class Volume"),
     ["cards/B2.toml: step 1: no proof holds `class Book`"]),
]

PAGES = [
    ("a page missing", gone("pages/STANDING.md"), False, ["pages/STANDING.md: MISSING PAGE: run `render`"]),
    ("a page edited by hand", edit("pages/roadmap/base.md", "- [ ] B3", "- [x] B3"), False,
     ["pages/roadmap/base.md: STALE PAGE: it is not what the data generates (run `render`, or undo the edit made by hand)"]),
    ("a page no data generates", plant("pages/cards/B9.md", "notes\n"), False,
     ["pages/cards/B9.md: a page that no data generates"]),
    ("a file that is no page", plant("pages/notes.md", "notes\n"), False, ["pages/notes.md: is no page: `render` keeps it"]),
    ("a page that links to itself", lambda root: linked("pages/cards/B9.md", "B9.md")(root), False,
     ["pages/cards/B9.md: whether it is a file cannot be told: Too many levels of symbolic links"]),
    ("raw HTML", noted('"a <b>note</b>"'), True, [NOTED + "holds raw HTML or a comment, which the page hides"]),
    ("struck text", noted('"a ~~note~~"'), True, [NOTED + "holds struck text, which the page shows as no longer holding"]),
    ("a heading", noted('"# a note"'), True, [NOTED + UNSAID]),
    ("an image", noted('"![a](b.png)"'), True, [NOTED + "holds an image, which the page shows in place of text"]),
    ("a link's title", noted('"[a](b \\"c\\")"'), True,
     [NOTED + "holds a link's title, which the page shows only under the pointer"]),
    ("a link with no text", noted('"[](b)"'), True, [NOTED + "holds a link with no text to read"]),
    ("no text", noted('"&nbsp;"'), True, [NOTED + "shows no text"]),
    ("an invisible character drawn", noted('"a &#8203; b"'), True, [NOTED + "draws a control or invisible character (U+200B)"]),
    ("a term with a backtick", edit("cards/B3.toml", 'proof_has = ["Accepted document"]', 'proof_has = ["Accepted `document"]'),
     True, ["pages/cards/B3.md: cards/B3.toml: step 1: proof_has, 1: is not drawn as code that holds the term as written: "
            "a backtick, or a space at its ends, changes it"]),
    ("a value that changes what stands around it", edit("cards/B3.toml", 'do = "Model the reader', 'do = "Model the `reader'),
     True, ["pages/cards/B3.md: cards/B3.toml: step 2: do: on the page the value does not appear as written: it changes "
            "what stands around it"]),
]

CASES = [(name, change, False, lines) for name, change, lines in SHAPE] + \
        [(name, change, True, lines) for name, change, lines in RULES] + PAGES


ONE = ["# Title\n\n- ", V("alpha", "x.toml", {"key": "a"}), "\n"]
NONE = ["# Title\n\nSome text of the generator.\n"]
UNREACHED = [
    ("a token drawn away", lambda html, n: re.sub(r"VALUEQ*\d+ZZ", "", html, count=1), ONE, "value-count",
     "p.md: the page's skeleton does not show each value once"),
    ("text past the page's end", lambda html, n: html + "<p>more</p>\n" if n == 2 else html, NONE, "page-holds-more",
     "p.md: the page holds more than the skeleton and the values"),
    ("a page that differs at its start", lambda html, n: "<p>x</p>\n" + html if n == 2 else html, NONE, "page-differs",
     "p.md: the generator's text: on the page the value does not appear as written: it changes what stands around it"),
]

DO = 'do = "Model the reader: name and document, with no repeated document."'
TITLE = 'title = "Base: the catalog and the loan"'
LEFT = [("roadmap/map.toml", 'was = "a phone app for the readers"', 'was = "kept in roadmap/*.toml"'),
        ("roadmap/map.toml", 'went = "withdrawn: the library serves at the desk, and the site already works well on a '
                             'phone"', 'went = "and in cards/*.toml"')]
NAMED = [
    ("a family's title that escapes its link", [("roadmap/map.toml", TITLE, TITLE[:-1] + '\\\\"')], "pages/ROADMAP.md",
     {"source": "roadmap/map.toml", "key": "about"}, {"file": "roadmap/map.toml", "place": {"family": "base", "key": "title"}}),
    ("a step that takes the next term's code", [("cards/B3.toml", DO, 'do = "a ``b"')], "pages/cards/B3.md",
     {"source": "cards/B3.toml", "step": "2", "key": "proof_has", "entry": "1"},
     {"file": "cards/B3.toml", "place": {"step": "2", "key": "do"}}),
    ("a delimiter dormant in another value", LEFT, "pages/ROADMAP.md", {"source": "roadmap/map.toml", "left": "X1", "key": "was"},
     {"file": "roadmap/map.toml", "place": {"family": "delivery", "key": "about"}}),
]

# The codes each mistake of `test_example.py` gives, in order.
MISTAKEN = {"a key with the wrong name": ["unknown-key", "key-missing"],
            "a dependency that is no item": ["depends-on-no-item"], "a cycle of dependencies": ["cycle", "stale-card", "started-before"],
            "a page edited by hand": ["page-stale"], "an item changed after its card was written": ["stale-card"],
            "a step ticked without its proof": ["proof-without-term"],
            "a value that hides text on the page": ["value-raw-html"]}

def dumped(table: dict) -> str:
    """A table as TOML text, as the tests' files need it: values, then each table and each list of tables."""
    def value(v):
        if isinstance(v, bool):
            return "true" if v else "false"
        if isinstance(v, (int, float)):
            return {"nan": "nan", "inf": "inf"}.get(repr(v), repr(v))
        if isinstance(v, list):
            return "[" + ", ".join(value(x) for x in v) + "]"
        if isinstance(v, dict):
            return "{ " + ", ".join(f'"{k}" = {value(x)}' for k, x in v.items()) + " }"
        return json.dumps(v) if isinstance(v, str) else v.isoformat()
    plain = [f'"{k}" = {value(v)}' for k, v in table.items() if not isinstance(v, dict) and not
             (isinstance(v, list) and v and all(isinstance(x, dict) for x in v))]
    tables = [f'\n["{k}"]\n' + "".join(f'"{n}" = {value(x)}\n' for n, x in v.items())
              for k, v in table.items() if isinstance(v, dict)]
    lists = [f'\n[["{k}"]]\n' + "".join(f'"{n}" = {value(x)}\n' for n, x in row.items())
             for k, v in table.items() if isinstance(v, list) and v and all(isinstance(x, dict) for x in v) for row in v]
    return "\n".join(plain) + "\n" + "".join(tables + lists)


# Where each key of each specification lives in the example: the file, and the path to its table there.
TABLES = [("roadmap/map.toml", ()), ("roadmap/map.toml", ("family", 0)), ("roadmap/map.toml", ("left", 0)),
          ("roadmap/base.toml", ("item", 3)), ("roadmap/base.toml", ("item", 4)), ("cards/B2.toml", ()),
          ("cards/B2.toml", ("read", 0)), ("cards/B2.toml", ("step", 0)), ("state/B2.toml", ()),
          ("state/B2.toml", ("done", "1")), ("state/B1.toml", ("closed",))]
KEYS = [model.MAP, model.FAMILY, model.LEFT, model.ITEM, model.ITEM, model.CARD, model.READ, model.STEP, model.STATE,
        model.TICK, model.CLOSING]
OTHERS = [[1], {"a": 1}, datetime.date(2026, 1, 1), 1, 1.5, float("nan"), float("inf"), True]


def raw(rel, data):
    return lambda root: (root / rel).write_bytes(data)


def folder(rel):
    def make(root):
        (root / rel).unlink(missing_ok=True)
        (root / rel).mkdir()
    return make


def linked(rel, target):
    return lambda root: (root / rel).symlink_to(target)


def fifo(rel):
    return lambda root: os.mkfifo(root / rel)


def locked_away(rel):
    return lambda root: (root / rel).chmod(0)


# A cause the tool knows, which made `check` fall before: (id, setup, codes, whether it needs to run as another user than
# root, and what status, render, marks, step B3 1 (proven), close B1 --again and watch --rounds 1 exit with).
SHAPED, RULED = (2, 2, 2, 2, 2, 0), (0, 0, 0, 0, 0, 0)
CAUSES = [
    ("a TOML not in UTF-8", raw("roadmap/delivery.toml", b"\xff\n"), ["file-unreadable"], False, SHAPED),
    ("a folder named as a card", folder("cards/B9.toml"), ["file-unreadable"], False, SHAPED),
    ("the map as a folder", folder("roadmap/map.toml"), ["file-unreadable"], False, SHAPED),
    ("a family as a folder", folder("roadmap/delivery.toml"), ["file-unreadable"], False, SHAPED),
    ("a card that links to itself", linked("cards/B9.toml", "B9.toml"), ["file-unreadable"], False, SHAPED),
    ("a card that links to nothing", linked("cards/B9.toml", "nowhere.toml"), ["file-unreadable"], False, SHAPED),
    ("a FIFO for a card", fifo("cards/B9.toml"), ["file-unreadable"], False, SHAPED),
    ("a TOML nested deep", raw("roadmap/delivery.toml", b"a = " + b"[" * 5000 + b"]" * 5000 + b"\n"), ["not-toml"],
     False, SHAPED),
    ("a file to read that is no text", raw("docs/architecture.md", b"\xff\xfe\n"), ["read-unreadable", "read-unreadable"],
     False, (0, 0, 0, 2, 0, 0)),
    ("a page not in UTF-8", raw("pages/STANDING.md", b"\xff\n"), ["page-stale"], False, RULED),
    ("a proof that cannot be read", locked_away("src/books/model.py"), ["proof-unreadable", "proof-without-term"], True,
     RULED),
    ("a page that cannot be read", locked_away("pages/STANDING.md"), ["page-stale"], True, RULED),
    ("cards that cannot be listed", locked_away("cards"), ["folder-unreadable"], True, SHAPED),
    ("a notch.toml that cannot be read", lambda root: (raw("notch.toml", b'language = "en"\n')(root),
                                                       locked_away("notch.toml")(root)), ["file-unreadable"], True, SHAPED),
    ("a notch.toml that links to nothing", linked("notch.toml", "shared/notch.toml"), ["file-unreadable"], False, SHAPED),
    ("a page that links to itself", linked("pages/cards/B9.md", "B9.md"), ["pages-entry-unreadable"], False,
     (0, 2, 0, 2, 2, 0)),
    ("a page the data generates that links to itself", lambda root: ((root / "pages/cards/B2.md").unlink(),
                                                                       linked("pages/cards/B2.md", "B2.md")(root)),
     ["page-stale", "path-link"], False, (0, 2, 0, 2, 2, 0)),
    ("a file deep in the pages that links to itself", lambda root: ((root / "pages/notes").mkdir(),
                                                                    linked("pages/notes/x.md", "x.md")(root)),
     ["pages-entry-unreadable"], False, RULED),
    ("a page that links into a folder locked away", lambda root: (plant("vault/B9.md", "notes\n")(root),
                                                                  linked("pages/cards/B9.md", "../../vault/B9.md")(root),
                                                                  locked_away("vault")(root)),
     ["pages-entry-unreadable"], True, (0, 2, 0, 2, 2, 0)),
    ("pages that cannot be listed", locked_away("pages/cards"),
     ["page-stale", "page-stale", "page-stale", "pages-folder-unreadable"], True, (0, 2, 0, 2, 2, 0)),
]
