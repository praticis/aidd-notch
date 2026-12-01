"""What can be asked of a project: check it, say where the work stands, write its pages, tick a step, close a card.
The command line calls only this module, and only this module writes."""
from __future__ import annotations

import shutil
from pathlib import Path

from aidd_notch import page_check, render as renderer, rules
from aidd_notch.marks import file_mark, mark
from aidd_notch.pages import FOLDER, build, markdown, stale
from aidd_notch.state import standing
from aidd_notch.store import CARDS, Roadmap, card_text, write


class Refused(Exception):
    """What was asked cannot be done on the project as it is."""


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
    """Writes every page again from the data; how many."""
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


def save(root: Path, name: str, card: dict) -> None:
    write(root / CARDS / f"{name}.toml", card_text(card))
    render(root)


def step(root: Path, name: str, n: int, by: str, on: str, found_ready: bool = False) -> list[str]:
    """Ticks step n of an item's card with the proof the step asks for, and writes the pages again."""
    card = sound(root).cards.get(name)
    if card is None or not 1 <= n <= len(card["step"]):
        raise Refused(f"there is no step {n} in a card of {name}")
    target = card["step"][n - 1]
    target["done"] = {"on": on, "by": by, "proof": list(target["proof"])} | ({"found_ready": True} if found_ready else {})
    save(root, name, card)
    return target["proof"]


def close(root: Path, name: str, by: str, on: str, commits: list[str]) -> None:
    card = sound(root).cards.get(name)
    if card is None or any("done" not in s for s in card["step"]):
        raise Refused(f"{name} has no card with every step ticked")
    card["closed"] = {"on": on, "by": by, "commits": commits}
    save(root, name, card)


def fmt(root: Path) -> int:
    """Writes each card in the form the tool writes one; how many."""
    rm = sound(root)
    for name, card in rm.cards.items():
        write(root / CARDS / f"{name}.toml", card_text(card))
    return len(rm.cards)
