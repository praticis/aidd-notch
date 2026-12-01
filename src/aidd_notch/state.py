"""Where each item stands. An item holds no state of its own: it is done when its card is closed, in progress when a
step of its card is ticked, and otherwise a sketch, waiting for its dependencies, or ready to start."""
from __future__ import annotations

from aidd_notch.store import Roadmap

KINDS = ("done", "progress", "ready", "waiting", "sketch")


def progress(card: dict) -> tuple[int, int]:
    steps = card.get("step", [])
    return sum("done" in step for step in steps), len(steps)


def closed(card: dict | None) -> bool:
    return bool(card) and "closed" in card and progress(card)[0] == progress(card)[1]


def states(rm: Roadmap) -> dict[str, tuple[str, list[str]]]:
    """Each item's state and the dependencies it still waits for: done, progress, sketch, waiting or ready."""
    done = {name for name in rm.items if closed(rm.cards.get(name))}
    out = {}
    for name, item in rm.items.items():
        waits = [dep for dep in item["depends_on"] if dep not in done]
        card = rm.cards.get(name)
        if name in done:
            out[name] = ("done", [])
        elif card and progress(card)[0]:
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


def next_step(card: dict) -> tuple[int, dict] | None:
    return next(((n, step) for n, step in enumerate(card["step"], 1) if "done" not in step), None)


def standing(rm: Roadmap) -> list[str]:
    """Where the work stands, as text: what `status` prints."""
    st = states(rm)
    names = by_kind(st)
    lines = [f"Done: {', '.join(names['done']) or 'none'}", "In progress:" + ("" if names["progress"] else " none")]
    for name in names["progress"]:
        card = rm.cards[name]
        done, total = progress(card)
        following = next_step(card)
        what = f"next step: {following[0]}. {following[1]['do']}" if following else "every step done; the author has yet to close it"
        lines.append(f"  {name} ({done} of {total} steps); {what}")
    ready = [f"{name} ({'has a card' if name in rm.cards else 'no card: write the card first'})" for name in names["ready"]]
    waiting = [f"{name} ← {', '.join(st[name][1])}" for name in names["waiting"]]
    return lines + [f"Can start: {', '.join(ready) or 'none'}", f"Waiting: {'; '.join(waiting) or 'none'}",
                    f"Sketches (no `done_when`): {', '.join(names['sketch']) or 'none'}",
                    f"No card: {', '.join(uncarded(rm, st)) or 'none'}"]
