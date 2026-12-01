"""The data on disk: the map, each family's items and the execution cards, read from TOML, and a card written back in
one form. TOML is the only source, and nothing here reads Markdown."""
from __future__ import annotations

import json
import os
import re
import tomllib
from pathlib import Path

from aidd_notch.model import CARD, CLOSED, DONE, FAMILY, FORMS, ITEM, LEFT, MAP, READ, STEP, fits, shape

MAP_FILE, ITEMS, CARDS = "roadmap/map.toml", "roadmap", "cards"


class Roadmap:
    def __init__(self, root: Path):
        self.root, self.found = root, []
        self.items: dict[str, dict] = {}
        self.where: dict[str, str] = {}
        self.families: list[tuple[dict, list[dict]]] = []
        self.cards: dict[str, dict] = {}
        self.map = self.read(MAP_FILE, MAP)
        for row in self.tables(self.map, "left"):
            self.found += shape(row, LEFT, f"{MAP_FILE}: left {row.get('id', '?')}")
        for meta in self.tables(self.map, "family"):
            self.found += shape(meta, FAMILY, f"{MAP_FILE}: family {meta.get('file', '?')}")
            if isinstance(meta.get("file"), str) and re.fullmatch(FORMS["name"], meta["file"]):
                self.family(meta)
        for path in sorted((root / CARDS).glob("*.toml")):
            self.card(path)

    def read(self, rel: str, spec: dict) -> dict:
        try:
            table = tomllib.loads((self.root / rel).read_text(encoding="utf-8"))
        except FileNotFoundError:
            self.found.append(f"{rel}: the file does not exist")
            return {}
        except tomllib.TOMLDecodeError as error:
            self.found.append(f"{rel}: is not valid TOML: {error}")
            return {}
        self.found += shape(table, spec, rel)
        return table

    @staticmethod
    def tables(table: dict, key: str) -> list[dict]:
        return table[key] if fits(table.get(key), "tables") else []

    def family(self, meta: dict) -> None:
        rel = f"{ITEMS}/{meta['file']}.toml"
        items = self.tables(self.read(rel, {"item": ("tables", True, None)}), "item")
        for item in items:
            name = item.get("id", "?")
            self.found += shape(item, ITEM, f"{rel}: {name}")
            if name in self.items:
                self.found.append(f"{rel}: {name} is an item twice (first in {self.where[name]})")
            else:
                self.items[name], self.where[name] = item, rel
        self.families.append((meta, items))

    def card(self, path: Path) -> None:
        rel = f"{CARDS}/{path.name}"
        card = self.read(rel, CARD)
        for read in self.tables(card, "read"):
            self.found += shape(read, READ, f"{rel}: read")
        for n, step in enumerate(self.tables(card, "step"), 1):
            self.found += shape(step, STEP, f"{rel}: step {n}")
            if isinstance(step.get("done"), dict):
                self.found += shape(step["done"], DONE, f"{rel}: step {n}: done")
        if isinstance(card.get("closed"), dict):
            self.found += shape(card["closed"], CLOSED, f"{rel}: closed")
        if card.get("item") != path.stem:
            self.found.append(f"{rel}: the file is named {path.stem} and the card says it is for item {card.get('item', '?')}")
        self.cards[path.stem] = card


def text(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def texts(values: list[str]) -> str:
    return "[" + ", ".join(text(value) for value in values) + "]"


def done_line(done: dict) -> str:
    parts = [f"on = {text(done['on'])}", f"by = {text(done['by'])}", f"proof = {texts(done['proof'])}"]
    parts += ["found_ready = true"] if done.get("found_ready") else []
    return "done = { " + ", ".join(parts) + " }"


def card_text(card: dict) -> str:
    """A card in the one form the tool writes it: the state of the work lives in the cards, and one way of writing them
    keeps a tick a one-line diff."""
    out = [f"item = {text(card['item'])}", f"item_mark = {text(card['item_mark'])}", f"executes = {text(card['executes'])}",
           f"repos = {texts(card['repos'])}", f"ordered = {'true' if card['ordered'] else 'false'}"]
    for key in ("do_not", "stop_if"):
        if key in card:
            out += [f"{key} = [", *(f"  {text(value)}," for value in card[key]), "]"]
    for read in card.get("read", []):
        out += ["", "[[read]]", f"path = {text(read['path'])}", f"mark = {text(read['mark'])}"]
    for step in card["step"]:
        out += ["", "[[step]]", f"do = {text(step['do'])}", f"proof = {texts(step['proof'])}"]
        out += [f"proof_has = {texts(step['proof_has'])}"] if "proof_has" in step else []
        out += [done_line(step["done"])] if "done" in step else []
    if "closed" in card:
        closed = card["closed"]
        out += ["", "[closed]", f"on = {text(closed['on'])}", f"by = {text(closed['by'])}", f"commits = {texts(closed['commits'])}"]
    return "\n".join(out) + "\n"


def write(path: Path, content: str) -> None:
    """A file written whole or not at all: a reader never sees half of it."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    partial.write_text(content, encoding="utf-8", newline="\n")
    os.replace(partial, path)
