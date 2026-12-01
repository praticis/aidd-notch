"""What the roadmap and its cards must hold, once each file has its shape: the rules of the items (one way to end,
who verifies, dependencies that exist and close no cycle) and of the cards (up to date with their item and with what they
tell to read, steps in order, each ticked step with its proof, nothing started before its dependencies closed)."""
from __future__ import annotations

from aidd_notch.marks import file_mark, mark
from aidd_notch.model import VERIFIERS
from aidd_notch.state import closed, progress
from aidd_notch.store import CARDS, Roadmap, card_text


def check(rm: Roadmap) -> list[str]:
    return items(rm) + cards(rm)


def items(rm: Roadmap) -> list[str]:
    found = []
    left = {row["id"] for row in rm.map.get("left", [])}
    for name, item in rm.items.items():
        at = f"{rm.where[name]}: {name}"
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
    return found + cycles({name: item["depends_on"] for name, item in rm.items.items()})


def cycles(edges: dict[str, list[str]]) -> list[str]:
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
    return [f"a cycle of dependencies: {' → '.join([*loop, loop[0]])}" for loop in loops]


def cards(rm: Roadmap) -> list[str]:
    found = []
    for name, card in rm.cards.items():
        at = f"{CARDS}/{name}.toml"
        item = rm.items.get(name)
        if item is None:
            found.append(f"{at}: is the card of an item that does not exist")
            continue
        if "sketch" in item:
            found.append(f"{at}: the item is a sketch: a card comes only after it has `done_when`")
        if card["item_mark"] != mark(item):
            found.append(f"{at}: STALE CARD: item {name} changed since the card was written (mark {card['item_mark']}, now "
                         f"{mark(item)}); reread the card against the item and update the mark")
        found += context(rm, card, at) + steps(rm, card, at)
        if progress(card)[0]:
            found += [f"{at}: started before {dep} closed" for dep in item["depends_on"] if not closed(rm.cards.get(dep))]
        if "closed" in card and progress(card)[0] != progress(card)[1]:
            found.append(f"{at}: closed with an open step")
        if card_text(card) != (rm.root / at).read_text(encoding="utf-8"):
            found.append(f"{at}: is not in the form the tool writes a card in: run `fmt`")
    return found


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


def steps(rm: Roadmap, card: dict, at: str) -> list[str]:
    found = []
    ticked = ["done" in step for step in card["step"]]
    if card["ordered"]:
        found += [f"{at}: step {n} ticked before step {ticked.index(False) + 1}"
                  for n, done in enumerate(ticked, 1) if done and not all(ticked[:n])]
    for n, step in enumerate(card["step"], 1):
        if "done" not in step:
            continue
        if sorted(step["done"]["proof"]) != sorted(step["proof"]):
            found.append(f"{at}: step {n}: the proof ticked is not the one the step asks for ({', '.join(step['proof'])})")
        files = [rm.root / path for path in step["proof"]]
        found += [f"{at}: step {n}: the proof {path} does not exist" for path, file in zip(step["proof"], files)
                  if not file.is_file()]
        held = "\n".join(file.read_text(encoding="utf-8", errors="replace") for file in files if file.is_file())
        found += [f"{at}: step {n}: no proof holds `{term}`" for term in step.get("proof_has", []) if term not in held]
    return found
