"""What can be asked of a project: check it, say where the work stands, write its pages, tick a step, close an item.
The command line calls only this module, and only this module writes. A tick and a closing go to the item's state file;
no command writes a card."""
from __future__ import annotations

import datetime
import shutil
from pathlib import Path

from aidd_notch import page_check, render as renderer, rules
from aidd_notch.marks import file_mark, mark, step_mark
from aidd_notch.pages import FOLDER, build, markdown, stale
from aidd_notch.state import progress, record, shifted, standing
from aidd_notch.store import STATES, Refused, Roadmap, formed, locked, state_text, unwritten, write


def sound(root: Path) -> Roadmap:
    """The project, when every file has its shape."""
    rm = Roadmap(root)
    if rm.found:
        raise Refused("the data is not in shape: run `check` and fix what it finds first")
    return rm


def check(root: Path) -> tuple[Roadmap, list[str], str]:
    """The project, its findings, and what was done about the pages."""
    rm = Roadmap(root)
    if rm.found:
        return rm, rm.found, "not looked at: fix the shape of the data first"
    found = rules.check(rm)
    pages = build(rm)
    found += stale(rm, pages)
    if why := renderer.unready():
        raise Refused(why)
    for path, parts in pages.items():
        found += page_check.check_page(path, parts)
    return rm, found, f"{len(pages)} generated, each checked against what the renderer draws"


def status(root: Path) -> list[str]:
    return standing(sound(root))


def render(root: Path) -> int:
    """Writes every page again from the data, under the lock; how many."""
    with locked(root):
        return write_pages(root)


def write_pages(root: Path) -> int:
    """The pages written again, by a write that already holds the lock."""
    rm = sound(root)
    pages = build(rm)
    shutil.rmtree(root / FOLDER, ignore_errors=True)
    for path, parts in pages.items():
        write(root / path, markdown(parts))
    return len(pages)


def marks(root: Path) -> list[str]:
    rm = sound(root)
    lines = [f"{name} @ {mark(item)}  ({rm.where[name]})" for name, item in rm.items.items()]
    for path in sorted({read["path"] for card in rm.cards.values() for read in card.get("read", [])}):
        lines.append(f"{path} @ {file_mark(root / path) if (root / path).is_file() else 'does not exist'}")
    return lines


def save(root: Path, name: str, state: dict) -> None:
    """Writes an item's state, refused before the disk when it would not be in shape or would not read back the same."""
    rel = f"{STATES}/{name}.toml"
    if why := unwritten(state, rel):
        raise Refused(f"the state of {name} would not be written: {why}")
    write(root / rel, state_text(state))
    write_pages(root)


def today() -> str:
    return datetime.date.today().isoformat()


def unshifted(name: str, card: dict | None, rec: dict) -> str | None:
    """Why ticking again is refused: it settles an edit, and is refused while a tick fits another step, which a step put
    before it or taken out does, so that it never settles on the step that took a ticked one's place."""
    if card and (shift := shifted(card, rec)):
        return f"step {shift[0]} of {name} moved to step {shift[1]}: put the step back where it was ticked"
    return None


def step(root: Path, name: str, n: int, by: str, on: str | None = None, found_ready: bool = False,
         again: bool = False) -> list[str]:
    """Ticks step n of an item's card, with the mark of what the step says now, and writes the pages again."""
    with locked(root):
        rm = sound(root)
        card, rec = rm.cards.get(name), record(rm, name)
        if card is None or not 1 <= n <= len(card["step"]):
            raise Refused(f"there is no step {n} in a card of {name}")
        if "closed" in rec:
            raise Refused(f"{name} is closed: a step of a closed item is not ticked")
        if (str(n) in rec["done"]) != again:
            raise Refused(f"step {n} of {name} is ticked: tick it again with --again" if not again
                          else f"step {n} of {name} is not ticked: there is nothing to tick again")
        if again and (why := unshifted(name, card, rec)):
            raise Refused(why)
        own = formed(rm.states.get(name, {}))
        tick = {"on": today() if on is None else on, "by": by, "mark": step_mark(card["step"][n - 1])}
        own.setdefault("done", {})[str(n)] = tick | ({"found_ready": True} if found_ready else {})
        save(root, name, own)
        return card["step"][n - 1]["proof"]


def unclosable(name: str, card: dict | None, rec: dict, asked: tuple) -> str | None:
    """Why an item cannot be closed as asked; none when it can. What the item's state allows comes first, a step moved
    before a step left open, then the flags. A closing again keeps who closed and when. A flag given is never taken as
    left out, even empty: its value is judged with the rest of the closing."""
    by, on, commits, again = asked
    ticked = card is not None and progress(card, rec)[0] == progress(card, rec)[1]
    moved = unshifted(name, card, rec) if again else None
    why = [(again and "closed" not in rec, f"{name} is not closed: close it without --again"),
           (not again and "closed" in rec, f"{name} is closed: settle a change with --again"),
           (moved, moved),
           (not ticked, f"{name} has no card with every step ticked"),
           (again and (by is not None or on is not None), "`close --again` keeps who closed and when: give no --by or --on"),
           (not again and by is None, "`close` needs --by, unless it is --again"),
           (not again and not commits, "`close` needs a --commit, one for each repository touched")]
    return next((text for fails, text in why if fails), None)


def close(root: Path, name: str, by: str | None, on: str | None, commits: list[str], again: bool = False) -> None:
    """Closes an item whose card has every step ticked. Closing again records the item and its steps as they are now,
    and keeps when and by whom it was closed, and its commits unless new ones are given."""
    with locked(root):
        rm = sound(root)
        card, rec = rm.cards.get(name), record(rm, name)
        if why := unclosable(name, card, rec, (by, on, commits, again)):
            raise Refused(why)
        own = formed(rm.states.get(name, {}))
        for n, tick in own.get("done", {}).items() if again else ():
            if int(n) <= len(card["step"]):
                tick["mark"] = step_mark(card["step"][int(n) - 1])
        kept = rec["closed"] if again else {"on": today() if on is None else on, "by": by}
        own["closed"] = {"on": kept["on"], "by": kept["by"], "item_mark": mark(rm.items[name]),
                         "commits": commits or kept["commits"]}
        save(root, name, own)
