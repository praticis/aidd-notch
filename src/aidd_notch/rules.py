"""What the roadmap, its cards and its state must hold, once each file has its shape: the rules of the items (one way
to end, who verifies, dependencies that exist and close no cycle), of the cards (an open item's card up to date with its
item and with what it tells to read, steps in order, each ticked step with its proof, nothing started before its
dependencies closed) and of the state (each tick fitting its step, a closed item as it was when it closed, no state
without its item, nor without its card but a closing that says it had none, and the one form the tool writes)."""
from __future__ import annotations

from aidd_notch.findings import Finding
from aidd_notch.labels import LABELS, english
from aidd_notch.marks import mark, step_mark, text_mark
from aidd_notch.model import VERIFIERS
from aidd_notch.reach import named
from aidd_notch.state import bare, closed, held, moved, progress, record, shifted
from aidd_notch.store import NOT_REGULAR, SETTINGS, Roadmap, opened, state_text


def check(rm: Roadmap) -> list[Finding]:
    return items(rm) + cards(rm) + state_files(rm) + labels_missing(rm)


def labels_missing(rm: Roadmap) -> list[Finding]:
    """In another language than English, each label the project does not give: no finding of shape, so a release that
    adds a label stops no write; the page draws the English until it comes."""
    language, given = rm.settings.language, dict(rm.settings.labels)
    if english(language):
        return []
    return [Finding("label-missing", SETTINGS, {"label": key}, {"language": language, "english": text})
            for key, text in LABELS.items() if key not in given]


def item_findings(rm: Roadmap, name: str, only: int | None = None, opened: frozenset[int] = frozenset()) -> list[Finding]:
    """What `check` finds for one item: its own rules, a cycle through it, its card's and its state's. The comparison of
    the state with its text on disk is left out: a write in progress has not written that text yet. With `only`, a tick
    ticked again answers for its own step's edit and not for another's, so two edited steps do not block each other.
    `opened` are the steps of a closed card whose proof is opened all the same: those a closing again marks anew."""
    found = item_rules(rm, name) + cycles(dependencies(rm), name) if name in rm.items else []
    card = rm.cards.get(name)
    return found + (card_rules(rm, name, card, only, opened) if card else []) + records(rm, name)


def items(rm: Roadmap) -> list[Finding]:
    return [line for name in rm.items for line in item_rules(rm, name)] + cycles(dependencies(rm))


def dependencies(rm: Roadmap) -> dict[str, list[str]]:
    return {name: item["depends_on"] for name, item in rm.items.items()}


def item_rules(rm: Roadmap, name: str) -> list[Finding]:
    item, left = rm.items[name], {row["id"] for row in rm.map.get("left", [])}
    file, at = rm.where[name], {"item": name}
    ends = [key for key in ("done_when", "sketch") if key in item]
    found = [Finding("two-ends" if ends else "no-end", file, at)] if len(ends) != 1 else []
    if ("sketch" in item) != ("first_step" in item):
        found.append(Finding("sketch-without-first-step", file, at))
    if item["verified_by"] not in VERIFIERS:
        found.append(Finding("unknown-verifier", file, at, {"verifiers": ", ".join(VERIFIERS)}))
    if item["verified_by"] == "author" and "verified_why" not in item:
        found.append(Finding("author-without-why", file, at))
    found += [Finding("left-still-item", file, at)] if name in left else []
    if "slice" in item and item["slice"] not in rm.settings.slices:
        found.append(Finding("slice-unlisted", file, at, {"slice": item["slice"]}))
    for dep in item["depends_on"]:
        if dep in left:
            found.append(Finding("depends-on-left", file, at, {"dep": dep}))
        elif dep not in rm.items:
            found.append(Finding("depends-on-no-item", file, at, {"dep": dep}))
    return found


def cycles(edges: dict[str, list[str]], through: str | None = None) -> list[Finding]:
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
    return [Finding("cycle", None, params={"cycle": [*loop, loop[0]]}) for loop in loops if through in (None, *loop)]


def cards(rm: Roadmap) -> list[Finding]:
    return [line for name, card in rm.cards.items() for line in card_rules(rm, name, card)]


def card_rules(rm: Roadmap, name: str, card: dict, only: int | None = None,
               opened: frozenset[int] = frozenset()) -> list[Finding]:
    at = f"{rm.layout.cards}/{name}.toml"
    item = rm.items.get(name)
    if item is None:
        return [Finding("card-of-no-item", at)]
    found = [Finding("card-of-sketch", at)] if "sketch" in item else []
    declared = [name for name, _ in rm.settings.repos]
    found += [Finding("repo-undeclared", at, params={"repo": repo}) for repo in card["repos"]
              if declared and repo not in declared]
    rec = record(rm, name)
    found += named(rm, card, at, "closed" in rec)
    found += closing(rm, name, card, rec, at) if "closed" in rec else current(rm, item, card, at)
    found += steps(rm, card, rec, at, opened) + ticks(name, card, rec, at, only)
    if progress(card, rec)[0]:
        found += [Finding("started-before", at, params={"dep": dep}) for dep in item["depends_on"]
                  if not closed(rm, dep)]
    return found


def current(rm: Roadmap, item: dict, card: dict, at: str) -> list[Finding]:
    """An open item's card against its item and against what it tells to read."""
    found = context(rm, card, at)
    if card["item_mark"] != mark(item):
        found.append(Finding("stale-card", at, params={"item": item["id"], "then": card["item_mark"], "now": mark(item)}))
    return found


def closing(rm: Roadmap, name: str, card: dict, rec: dict, at: str) -> list[Finding]:
    """A closed item: every step ticked, and the item as it was when it closed. Its card is no longer compared with the
    item: the closing is. A card that came after a closing with none is one finding."""
    if bare(rec):
        return [Finding("closed-with-no-card", at)]
    found = [Finding("closed-with-open-step", at)] if progress(card, rec)[0] != progress(card, rec)[1] else []
    then, now = rec["closed"]["item_mark"], mark(rm.items[name])
    if then != now:
        found.append(Finding("item-changed-after-closing", f"{rm.layout.state}/{name}.toml", {"item": name},
                             {"then": then, "now": now}))
    return found


def uncarded_closing(rm: Roadmap, name: str, shut: dict, rel: str) -> list[Finding]:
    """The closing of an item with no card: an item with an end, as it was when it closed, after its dependencies, and
    at most one commit of each repository declared; with none declared, one commit."""
    item, at = rm.items[name], {"item": name}
    found = [] if "done_when" in item else [Finding("closed-sketch", rel, at)]
    if shut["item_mark"] != mark(item):
        found.append(Finding("item-changed-after-closing", rel, at, {"then": shut["item_mark"], "now": mark(item)}))
    found += [Finding("closed-before", rel, at, {"dep": dep}) for dep in item["depends_on"] if not closed(rm, dep)]
    names, declared = [commit.split("@", 1)[0] for commit in shut["commits"]], {repo for repo, _ in rm.settings.repos}
    once = len(set(names)) == len(names)
    fits = once and set(names) <= declared if declared else len(names) == 1
    return found if fits else [*found, Finding("closing-commits-no-card", rel, at)]


def ticks(name: str, card: dict, rec: dict, at: str, only: int | None = None) -> list[Finding]:
    """Each tick against what its step says now: an edit is ticked again, and a step that moved is put back."""
    found = []
    again = f"close {name} --again" if "closed" in rec else f"step {name} N --again"
    # While a tick fits another step, the tool refuses `--again`: the finding names only what it accepts.
    changed = "step-changed-while-moved" if shifted(card, rec) else "step-changed"
    for n, step in enumerate(card["step"], 1):
        kept = rec["done"].get(str(n))
        if kept is None or kept["mark"] == step_mark(step):
            continue
        k = moved(card, rec, n)
        if not k and only not in (None, n):
            continue
        found.append(Finding("step-moved", at, {"step": str(n)}, {"fits": k}) if k else
                     Finding(changed, at, {"step": str(n)}, {"again": again}))
    return found


def state_files(rm: Roadmap) -> list[Finding]:
    """Each state file against its item, its card, and the one form the tool writes it in."""
    found = []
    for name, own in rm.states.items():
        rel = f"{rm.layout.state}/{name}.toml"
        found += records(rm, name)
        if name in rm.items and (name in rm.cards or bare(held(own))) and state_text(own) != opened(rm.root, rel)[0]:
            found.append(Finding("state-out-of-form", rel))
    return found


def records(rm: Roadmap, name: str) -> list[Finding]:
    """An item's state against its item and its card: a record of a step the card does not have is no tick."""
    rel, own = f"{rm.layout.state}/{name}.toml", rm.states.get(name)
    if own is None:
        return []
    if name in rm.items and name not in rm.cards and bare(held(own)):
        return uncarded_closing(rm, name, own["closed"], rel)
    if name not in rm.items or name not in rm.cards:
        return [Finding("state-without-card" if name in rm.items else "state-of-no-item", rel)]
    card, rec = rm.cards[name], held(own)
    return [Finding("tick-without-step-fits", rel, {"tick": n}, {"fits": k}) if k else
            Finding("tick-without-step", rel, {"tick": n})
            for n in rec["done"] if int(n) > len(card["step"]) for k in [moved(card, rec, int(n))]]


def context(rm: Roadmap, card: dict, at: str) -> list[Finding]:
    found = []
    for read in card.get("read", []):
        text, why = opened(rm.root, read["path"])
        if text is None and why in (None, NOT_REGULAR):
            found.append(Finding("read-missing", at, params={"path": read["path"]}))
        elif why:
            found.append(Finding("read-unreadable", at, params={"path": read["path"], "detail": why}))
        elif text_mark(text) != read["mark"]:
            found.append(Finding("context-changed", at, params={"path": read["path"], "then": read["mark"],
                                                                 "now": text_mark(text)}))
    return found


def steps(rm: Roadmap, card: dict, rec: dict, at: str, opened: frozenset[int] = frozenset()) -> list[Finding]:
    """The order of the ticks, and the proof of each ticked step of an open card. A closed card's proof is not opened
    again: its closing attests it, as a closing with a proof missing is refused, and today's files may move on."""
    found = []
    ticked = [str(n) in rec["done"] for n in range(1, len(card["step"]) + 1)]
    if card["ordered"]:
        found += [Finding("ticked-out-of-order", at, {"step": str(n)}, {"first": ticked.index(False) + 1})
                  for n, done in enumerate(ticked, 1) if done and not all(ticked[:n])]
    for n, step in enumerate(card["step"], 1):
        if not ticked[n - 1] or ("closed" in rec and n not in opened):
            continue
        unread, held = proofs(rm, step, at, n)
        found += unread + [Finding("proof-without-term", at, {"step": str(n)}, {"term": term})
                           for term in step.get("proof_has", []) if term not in held]
    return found


def proofs(rm: Roadmap, step: dict, at: str, n: int) -> tuple[list[Finding], str]:
    """Why a step's proofs fall short of being read, and the text of those that are."""
    found, held = [], []
    for path in step["proof"]:
        text, why = opened(rm.root, path, errors="replace")
        if text is None:
            found.append(Finding("proof-missing", at, {"step": str(n)}, {"path": path}) if why in (None, NOT_REGULAR) else
                         Finding("proof-unreadable", at, {"step": str(n)}, {"path": path, "detail": why}))
        held.append(text or "")
    return found, "\n".join(held)
