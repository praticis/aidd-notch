"""What the roadmap, its cards and its state must hold, once each file has its shape: the rules of the items (one way
to end, who verifies, dependencies that exist and close no cycle), of the cards (an open item's card up to date with its
item and with what it tells to read, steps in order, each ticked step with its proof, nothing started before its
dependencies closed) and of the state (each tick fitting its step, a closed item as it was when it closed, no state
without its item and card, and the one form the tool writes)."""
from __future__ import annotations

from aidd_notch.marks import file_mark, mark, step_mark
from aidd_notch.model import VERIFIERS
from aidd_notch.state import closed, held, moved, progress, record, shifted
from aidd_notch.store import CARDS, STATES, Roadmap, state_text


def check(rm: Roadmap) -> list[str]:
    return items(rm) + cards(rm) + state_files(rm)


def item_findings(rm: Roadmap, name: str, only: int | None = None, opened: frozenset[int] = frozenset()) -> list[str]:
    """What `check` finds for one item: its own rules, a cycle through it, its card's and its state's. The comparison of
    the state with its text on disk is left out: a write in progress has not written that text yet. With `only`, a tick
    ticked again answers for its own step's edit and not for another's, so two edited steps do not block each other.
    `opened` are the steps of a closed card whose proof is opened all the same: those a closing again marks anew."""
    found = item_rules(rm, name) + cycles(dependencies(rm), name) if name in rm.items else []
    card = rm.cards.get(name)
    return found + (card_rules(rm, name, card, only, opened) if card else []) + records(rm, name)


def items(rm: Roadmap) -> list[str]:
    return [line for name in rm.items for line in item_rules(rm, name)] + cycles(dependencies(rm))


def dependencies(rm: Roadmap) -> dict[str, list[str]]:
    return {name: item["depends_on"] for name, item in rm.items.items()}


def item_rules(rm: Roadmap, name: str) -> list[str]:
    item, left, at = rm.items[name], {row["id"] for row in rm.map.get("left", [])}, f"{rm.where[name]}: {name}"
    found = []
    ends = [key for key in ("done_when", "sketch") if key in item]
    if len(ends) != 1:
        found.append(f"{at}: " + ("has `done_when` and `sketch`: it is one or the other" if ends
                                  else "has neither `done_when` nor `sketch`"))
    if ("sketch" in item) != ("first_step" in item):
        found.append(f"{at}: `sketch` and `first_step` go together: a sketch says what is missing and the first step")
    if item["verified_by"] not in VERIFIERS:
        found.append(f"{at}: `verified_by` is one of: {', '.join(VERIFIERS)}")
    if item["verified_by"] == "author" and "verified_why" not in item:
        found.append(f"{at}: when the author verifies, `verified_why` says why")
    found += [f"{at}: is listed as having left the roadmap and is still an item"] if name in left else []
    for dep in item["depends_on"]:
        if dep in left:
            found.append(f"{at}: depends on {dep}, which left the roadmap")
        elif dep not in rm.items:
            found.append(f"{at}: depends on {dep}, which is no item")
    return found


def cycles(edges: dict[str, list[str]], through: str | None = None) -> list[str]:
    loops, state = [], {}
    for start in (node for node in edges if node not in state):
        path, walk = [start], [iter(edges[start])]
        state[start] = 1
        while walk:
            dep = next(walk[-1], None)
            if dep is None:
                state[path.pop()] = 2
                walk.pop()
            elif state.get(dep) == 1:
                loops.append(path[path.index(dep):])
            elif dep in edges and dep not in state:
                state[dep] = 1
                path.append(dep)
                walk.append(iter(edges[dep]))
    return [f"a cycle of dependencies: {' → '.join([*loop, loop[0]])}" for loop in loops if through in (None, *loop)]


def cards(rm: Roadmap) -> list[str]:
    return [line for name, card in rm.cards.items() for line in card_rules(rm, name, card)]


def card_rules(rm: Roadmap, name: str, card: dict, only: int | None = None,
               opened: frozenset[int] = frozenset()) -> list[str]:
    at = f"{CARDS}/{name}.toml"
    item = rm.items.get(name)
    if item is None:
        return [f"{at}: is the card of an item that does not exist"]
    found = [f"{at}: the item is a sketch: a card comes only after it has `done_when`"] if "sketch" in item else []
    rec = record(rm, name)
    found += closing(rm, name, card, rec, at) if "closed" in rec else current(rm, item, card, at)
    found += steps(rm, card, rec, at, opened) + ticks(name, card, rec, at, only)
    if progress(card, rec)[0]:
        found += [f"{at}: started before {dep} closed" for dep in item["depends_on"]
                  if not closed(rm.cards.get(dep), record(rm, dep))]
    return found


def current(rm: Roadmap, item: dict, card: dict, at: str) -> list[str]:
    """An open item's card against its item and against what it tells to read."""
    found = context(rm, card, at)
    if card["item_mark"] != mark(item):
        found.append(f"{at}: STALE CARD: item {item['id']} changed since the card was written (mark {card['item_mark']}, "
                     f"now {mark(item)}); reread the card against the item and update the mark")
    return found


def closing(rm: Roadmap, name: str, card: dict, rec: dict, at: str) -> list[str]:
    """A closed item: every step ticked, and the item as it was when it closed. Its card is no longer compared with the
    item: the closing is."""
    found = [f"{at}: closed with an open step"] if progress(card, rec)[0] != progress(card, rec)[1] else []
    then, now = rec["closed"]["item_mark"], mark(rm.items[name])
    if then != now:
        found.append(f"{STATES}/{name}.toml: {name}: ITEM CHANGED AFTER CLOSING (mark {then}, now {now}); reread the "
                     f"closing against the item and record it with `close {name} --again`")
    return found


def ticks(name: str, card: dict, rec: dict, at: str, only: int | None = None) -> list[str]:
    """Each tick against what its step says now: an edit is ticked again, and a step that moved is put back."""
    found = []
    again = f"close {name} --again" if "closed" in rec else f"step {name} N --again"
    # While a tick fits another step, the tool refuses `--again`: the finding names only what it accepts.
    fix = (f"first put back the steps out of place: `{again}` is refused while a tick fits another step"
           if shifted(card, rec) else f"tick it again with `{again}`, or put that step back")
    for n, step in enumerate(card["step"], 1):
        kept = rec["done"].get(str(n))
        if kept is None or kept["mark"] == step_mark(step):
            continue
        k = moved(card, rec, n)
        if not k and only not in (None, n):
            continue
        found.append(f"{at}: step {n}: STEP MOVED: its tick fits step {k} now; a ticked step keeps its place" if k else
                     f"{at}: step {n}: STEP CHANGED: it was edited after its tick, or it took the place of a ticked step "
                     f"taken out; {fix}")
    return found


def state_files(rm: Roadmap) -> list[str]:
    """Each state file against its item, its card, and the one form the tool writes it in."""
    found = []
    for name, own in rm.states.items():
        rel = f"{STATES}/{name}.toml"
        found += records(rm, name)
        if name in rm.items and name in rm.cards and state_text(own) != (rm.root / rel).read_text(encoding="utf-8"):
            found.append(f"{rel}: is not in the form the tool writes it in")
    return found


def records(rm: Roadmap, name: str) -> list[str]:
    """An item's state against its item and its card: a record of a step the card does not have is no tick."""
    rel, own = f"{STATES}/{name}.toml", rm.states.get(name)
    if own is None:
        return []
    if name not in rm.items or name not in rm.cards:
        return [f"{rel}: is the state of an item " + ("with no card" if name in rm.items else "that does not exist")]
    card, rec = rm.cards[name], held(own)
    return [f"{rel}: done {n}: the card has no step {n}" + (f"; its tick fits step {k} now" if k else "")
            for n in rec["done"] if int(n) > len(card["step"]) for k in [moved(card, rec, int(n))]]


def context(rm: Roadmap, card: dict, at: str) -> list[str]:
    found = []
    for read in card.get("read", []):
        path = rm.root / read["path"]
        if not path.is_file():
            found.append(f"{at}: tells to read {read['path']}, which does not exist")
        elif file_mark(path) != read["mark"]:
            found.append(f"{at}: CONTEXT CHANGED: {read['path']} changed since the card was written (mark {read['mark']}, "
                         f"now {file_mark(path)}); reread the card against the new text and update the mark")
    return found


def steps(rm: Roadmap, card: dict, rec: dict, at: str, opened: frozenset[int] = frozenset()) -> list[str]:
    """The order of the ticks, and the proof of each ticked step of an open card. A closed card's proof is not opened
    again: its closing attests it, as a closing with a proof missing is refused, and today's files may move on."""
    found = []
    ticked = [str(n) in rec["done"] for n in range(1, len(card["step"]) + 1)]
    if card["ordered"]:
        found += [f"{at}: step {n} ticked before step {ticked.index(False) + 1}"
                  for n, done in enumerate(ticked, 1) if done and not all(ticked[:n])]
    for n, step in enumerate(card["step"], 1):
        if not ticked[n - 1] or ("closed" in rec and n not in opened):
            continue
        files = [rm.root / path for path in step["proof"]]
        found += [f"{at}: step {n}: the proof {path} does not exist" for path, file in zip(step["proof"], files)
                  if not file.is_file()]
        held = "\n".join(file.read_text(encoding="utf-8", errors="replace") for file in files if file.is_file())
        found += [f"{at}: step {n}: no proof holds `{term}`" for term in step.get("proof_has", []) if term not in held]
    return found
