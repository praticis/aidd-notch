"""Where each item stands. An item holds no state of its own: its state file says which steps of its card are ticked and
whether it is closed. It is done when closed, in progress when a step is ticked, and otherwise a sketch, waiting for its
dependencies, or ready to start."""
from __future__ import annotations

from aidd_notch.marks import step_mark
from aidd_notch.store import Roadmap

KINDS = ("done", "progress", "ready", "waiting", "sketch")


def record(rm: Roadmap, name: str) -> dict:
    """An item's state as the tool reads it: always with `done`, and with `closed` once it is closed."""
    return joined(rm.cards.get(name), rm.states.get(name, {}))


def joined(card: dict | None, own: dict) -> dict:
    """The state file, with a tick or a closing still written in the card while the cards are being moved to state
    files: a tick of the card takes the mark of its step now, a closing the card's mark of its item, and the file
    wins."""
    steps = (card or {}).get("step", [])
    done = {str(n): {"on": s["done"]["on"], "by": s["done"]["by"], "mark": step_mark(s)} for n, s in enumerate(steps, 1)
            if "done" in s}
    out = {"done": done | own.get("done", {})}
    if card and "closed" in card:
        out["closed"] = card["closed"] | {"item_mark": card["item_mark"]}
    return out | ({"closed": own["closed"]} if "closed" in own else {})


def progress(card: dict, rec: dict) -> tuple[int, int]:
    steps = card.get("step", [])
    return sum(str(n) in rec["done"] for n in range(1, len(steps) + 1)), len(steps)


def closed(card: dict | None, rec: dict) -> bool:
    return bool(card) and "closed" in rec and progress(card, rec)[0] == progress(card, rec)[1]


def moved(card: dict, rec: dict, n: int) -> int | None:
    """The step a tick of step n now fits, when it is another: a step was put before it or taken out, so its tick is no
    edit to settle by ticking again."""
    now = [step_mark(step) for step in card["step"]]
    kept = rec["done"].get(str(n), {}).get("mark")
    return now.index(kept) + 1 if kept in now and kept != now[n - 1] else None


def states(rm: Roadmap) -> dict[str, tuple[str, list[str]]]:
    """Each item's state and the dependencies it still waits for: done, progress, sketch, waiting or ready."""
    done = {name for name in rm.items if closed(rm.cards.get(name), record(rm, name))}
    out = {}
    for name, item in rm.items.items():
        waits = [dep for dep in item["depends_on"] if dep not in done]
        card = rm.cards.get(name)
        if name in done:
            out[name] = ("done", [])
        elif card and progress(card, record(rm, name))[0]:
            out[name] = ("progress", waits)
        elif "sketch" in item:
            out[name] = ("sketch", waits)
        else:
            out[name] = ("waiting", waits) if waits else ("ready", [])
    return out


def by_kind(st: dict[str, tuple[str, list[str]]]) -> dict[str, list[str]]:
    return {kind: [name for name, (state, _) in st.items() if state == kind] for kind in KINDS}


def uncarded(rm: Roadmap, st: dict[str, tuple[str, list[str]]]) -> list[str]:
    """The items that could be worked on and have no card yet."""
    return [name for name, (state, _) in st.items() if state in ("ready", "waiting") and name not in rm.cards]


def next_step(card: dict, rec: dict) -> tuple[int, dict] | None:
    return next(((n, step) for n, step in enumerate(card["step"], 1) if str(n) not in rec["done"]), None)


def standing(rm: Roadmap) -> list[str]:
    """Where the work stands, as text: what `status` prints."""
    st = states(rm)
    names = by_kind(st)
    lines = [f"Done: {', '.join(names['done']) or 'none'}", "In progress:" + ("" if names["progress"] else " none")]
    for name in names["progress"]:
        card, rec = rm.cards[name], record(rm, name)
        done, total = progress(card, rec)
        following = next_step(card, rec)
        what = f"next step: {following[0]}. {following[1]['do']}" if following else "every step done; the author has yet to close it"
        lines.append(f"  {name} ({done} of {total} steps); {what}")
    ready = [f"{name} ({'has a card' if name in rm.cards else 'no card: write the card first'})" for name in names["ready"]]
    waiting = [f"{name} ← {', '.join(st[name][1])}" for name in names["waiting"]]
    return lines + [f"Can start: {', '.join(ready) or 'none'}", f"Waiting: {'; '.join(waiting) or 'none'}",
                    f"Sketches (no `done_when`): {', '.join(names['sketch']) or 'none'}",
                    f"No card: {', '.join(uncarded(rm, st)) or 'none'}"]
