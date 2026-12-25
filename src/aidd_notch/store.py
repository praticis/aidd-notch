"""The data on disk: the map, each family's items, the execution cards and the state of each item, read from TOML, and
the state written back in one form, under the project's lock. TOML is the only source, and nothing here reads
Markdown."""
from __future__ import annotations

import contextlib
import copy
import errno
import json
import os
import re
import stat
import tomllib
from dataclasses import dataclass
from pathlib import Path

from aidd_notch.findings import Finding
from aidd_notch.inside import placed
from aidd_notch.labels import LABELS, refused
from aidd_notch.model import (CARD, CLOSING, FAMILY, FORMS, ITEM, LEFT, MAP, NOTCH, PATHS, READ, REPO, STATE, STEP, TICK,
                              fits, shape)

MAP_FILE, ITEMS, CARDS, STATES = "roadmap/map.toml", "roadmap", "cards", "state"


class Refused(Exception):
    """What was asked cannot be done on the project as it is: a sentence, and the findings that are why, as data, which
    the command line says after it, one to a line, or on its line when `inline`."""

    def __init__(self, why: str, found: list[Finding] | tuple = (), inline: bool = False):
        super().__init__(why)
        self.found, self.inline = list(found), inline


@dataclass(frozen=True)
class Layout:
    """The folders of a project: today's, unless its `notch.toml` gives others. The map is in the roadmap's folder."""
    roadmap: str = ITEMS
    cards: str = CARDS
    state: str = STATES
    pages: str = "pages"

    @property
    def map_file(self) -> str:
        return f"{self.roadmap}/map.toml"


SETTINGS = "notch.toml"


@dataclass(frozen=True)
class Settings:
    """What a project's `notch.toml` gives: its folders, its language, its labels and its repositories, each by name
    with its path from the root. Without the file, today's: English, and no repository declared."""
    layout: Layout = Layout()
    language: str = "en"
    labels: tuple = ()
    repos: tuple = ()
    slices: tuple = ()


def settings(root: Path) -> tuple[Settings, list[Finding]]:
    """The project's settings, from its `notch.toml`, and what is wrong in that file, a finding of shape each. While
    there is one, the settings are today's, and no folder is read or written by them. A `notch.toml` that is there and not
    found, a link to nothing, does not read: today's folders are not the ones it means."""
    text, why = opened(root, SETTINGS)
    if text is None and why is None and not os.path.lexists(root / SETTINGS):
        return Settings(), []
    if text is None:
        return Settings(), [Finding("file-unreadable", SETTINGS, params={"detail": why or "No such file or directory"})]
    return told(text)


def told(text: str) -> tuple[Settings, list[Finding]]:
    """What the text of a `notch.toml` gives, and what is wrong in it."""
    try:
        table = tomllib.loads(text)
    except (tomllib.TOMLDecodeError, RecursionError) as error:
        return Settings(), [Finding("not-toml", SETTINGS, params={"detail": str(error)})]
    found = shape(table, NOTCH, SETTINGS, {})
    given = table.get("paths") if isinstance(table.get("paths"), dict) else {}
    labels = table.get("labels") if isinstance(table.get("labels"), dict) else {}
    rows = Roadmap.tables(table, "repo")
    found += (shape(given, PATHS, SETTINGS, {"table": "paths"}) if given else []) + labelled(labels) + declared(rows)
    found += [] if found else overlaps({**{key: key for key in PATHS}, **given})
    if found:
        return Settings(), found
    return Settings(Layout(**given), table.get("language", "en"), tuple(labels.items()),
                    tuple((row["name"], row["path"]) for row in rows), tuple(table.get("slices", ()))), []


def labelled(labels: dict) -> list[Finding]:
    """Each label a project gives: a key of the catalogue, a text of one line with no space at its ends, and the slots
    its key declares, each once, as `{name}`, with no other brace: a slot is filled by name, never by `str.format`."""
    found = []
    for key, text in labels.items():
        at = {"label": key}
        if key not in LABELS:
            found.append(Finding("label-unknown", SETTINGS, at))
        elif not isinstance(text, str):
            found.append(Finding("wrong-kind", SETTINGS, at, {"kind": "str"}))
        elif not text.strip():
            found.append(Finding("text-empty", SETTINGS, at))
        elif why := refused(key, text):
            found.append(Finding(why[0], SETTINGS, at, why[1]))
    return found


def declared(rows: list[dict]) -> list[Finding]:
    """The repositories a project declares: each with its name, once, and its path, never absolute, and one at most at
    the root's. A finding says which by its number among them, from 1, since a row without its name has nothing else to
    be told by."""
    names, roots = set(), {str(row.get("name")) for row in rows if row.get("path") == "."}
    found = [Finding("repo-root-twice", SETTINGS)] if len(roots) > 1 else []
    for n, row in enumerate(rows, 1):
        found += shape(row, REPO, SETTINGS, {"repo": str(n)})
        if isinstance(row.get("name"), str):
            found += [Finding("repo-twice", SETTINGS, params={"name": row["name"]})] if row["name"] in names else []
            names.add(row["name"])
    return found


def overlaps(folders: dict[str, str]) -> list[Finding]:
    """Two folders that are one, or one inside the other, compared without case: a disk may not tell them apart."""
    keys = list(folders)
    return [Finding("folders-overlap", SETTINGS, params={"key": a, "other": b}) for i, a in enumerate(keys)
            for b in keys[i + 1:] if (x := folders[a].lower()) == (y := folders[b].lower()) or
            x.startswith(f"{y}/") or y.startswith(f"{x}/")]


class Roadmap:
    def __init__(self, root: Path):
        self.root = root
        self.settings, self.found = settings(root)
        layout = self.layout = self.settings.layout
        self.items: dict[str, dict] = {}
        self.where: dict[str, str] = {}
        self.families: list[tuple[dict, list[dict]]] = []
        self.cards: dict[str, dict] = {}
        self.states: dict[str, dict] = {}
        self.map: dict = {}
        if self.found:
            return
        self.map = self.read(layout.map_file, MAP) or {}
        for row in self.tables(self.map, "left"):
            self.found += shape(row, LEFT, layout.map_file, {"left": f"{row.get('id', '?')}"})
        files = set()
        for meta in self.tables(self.map, "family"):
            at = {"family": f"{meta.get('file', '?')}"}
            self.found += shape(meta, FAMILY, layout.map_file, at)
            if isinstance(meta.get("file"), str) and re.fullmatch(FORMS["family"], meta["file"]):
                self.found += [Finding("family-twice", layout.map_file, at)] if meta["file"] in files else []
                files.add(meta["file"])
                self.family(meta)
        for path in self.listing(layout.cards):
            self.card(path)
        for path in self.listing(layout.state):
            rel = f"{layout.state}/{path.name}"
            if (state := self.read(rel, STATE, listed=True)) is not None:
                self.states[path.stem] = state
                self.found += state_shape(state, rel)

    def listing(self, folder: str) -> list[Path]:
        paths, why = listed(self.root, folder)
        if why:
            self.found.append(Finding("folder-unreadable", folder, params={"detail": why}))
        return paths

    def read(self, rel: str, spec: dict, listed: bool = False) -> dict | None:
        """A file of the data, against its shape; none when it does not read. A file a folder lists exists: one that
        is not found then, a link to nothing, does not read."""
        text, why = opened(self.root, rel)
        if text is None:
            missing = why is None and not listed
            self.found.append(Finding("file-missing", rel) if missing else
                              Finding("file-unreadable", rel, params={"detail": why or "No such file or directory"}))
            return None
        try:
            table = tomllib.loads(text)
        except (tomllib.TOMLDecodeError, RecursionError) as error:
            self.found.append(Finding("not-toml", rel, params={"detail": str(error)}))
            return None
        self.found += shape(table, spec, rel, {})
        return table

    @staticmethod
    def tables(table: dict, key: str) -> list[dict]:
        return table[key] if fits(table.get(key), "tables") else []

    def family(self, meta: dict) -> None:
        rel = f"{self.layout.roadmap}/{meta['file']}.toml"
        items = self.tables(self.read(rel, {"item": ("tables", True, None)}) or {}, "item")
        for item in items:
            name = f"{item.get('id', '?')}"
            self.found += shape(item, ITEM, rel, {"item": name})
            if name in self.items:
                self.found.append(Finding("item-twice", rel, {"item": name}, {"first": self.where[name]}))
            else:
                self.items[name], self.where[name] = item, rel
        self.families.append((meta, items))

    def card(self, path: Path) -> None:
        rel = f"{self.layout.cards}/{path.name}"
        card = self.read(rel, CARD, listed=True)
        if card is None:
            return
        for k, read in enumerate(self.tables(card, "read"), 1):
            self.found += shape(read, READ, rel, {"read": str(k)})
        for n, step in enumerate(self.tables(card, "step"), 1):
            self.found += shape(step, STEP, rel, {"step": str(n)})
        if card.get("item") != path.stem:
            self.found.append(Finding("card-named-otherwise", rel, params={"name": path.stem, "item": f"{card.get('item', '?')}"}))
        self.cards[path.stem] = card


# What `opened` says of a folder, a FIFO or a device: where a page, a proof or a file to read should be, it is one missing.
NOT_REGULAR = "is not a regular file"


# A read that follows no link at the end of a path just resolved, waits for no writer, and takes the bytes as they are.
READ_FLAGS = os.O_RDONLY | getattr(os, "O_NOFOLLOW", 0) | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_BINARY", 0)


def resolved(base: Path, rel: str) -> tuple[str | None, str | None]:
    """Where a path of the project resolves, every link followed, under the base's own name, or why it is not read: one
    that lands outside the base, as the base itself resolves (on macOS `/tmp` is a link) or as the disk knows it, or in
    `.git`, is not, nor one whose links never end, nor one with a name the locale's encoding has no letters for."""
    try:
        base_at = Path(os.path.realpath(base))
        parts = placed(base_at, rel)
    except RecursionError:
        return None, os.strerror(errno.ELOOP)
    except FileNotFoundError:
        return None, None
    except OSError as why:
        return None, why.strerror or str(why)
    # The base's own name: what opens is inside it by name, the file the disk matched to the resolved one.
    return (None, parts) if isinstance(parts, str) else (str(base_at.joinpath(*parts)), None)


def opened(base: Path, rel: str, errors: str = "strict") -> tuple[str | None, str | None]:
    """A file's text, or the reason it does not read as text; none for both when it does not exist. It is read where it
    resolves, only inside the project's root, and opened as it was checked: one that is not a regular file (a folder, a
    FIFO, whose read would wait for a writer) is said from its `stat`, and a link put at its place since is not
    followed."""
    where, why = resolved(base, rel)
    if where is None:
        return None, why
    try:
        if not stat.S_ISREG(os.stat(where).st_mode):
            return None, NOT_REGULAR
        return text_of(os.open(where, READ_FLAGS), errors)
    except FileNotFoundError:
        return None, None
    except OSError as error:
        return None, error.strerror or str(error)


def text_of(handle: int, errors: str) -> tuple[str | None, str | None]:
    """The text at an open file, read as `read_text` reads it, any line end for one; or why not, the file closed."""
    try:
        regular = stat.S_ISREG(os.fstat(handle).st_mode)
    except OSError as why:
        os.close(handle)
        return None, why.strerror or str(why)
    if not regular:
        os.close(handle)
        return None, NOT_REGULAR
    with os.fdopen(handle, encoding="utf-8", errors=errors) as source:
        try:
            return source.read(), None
        except UnicodeDecodeError as why:
            return None, str(why)
        except OSError as why:
            return None, why.strerror or str(why)


def listed(base: Path, rel: str) -> tuple[list[Path], str | None]:
    """The TOML files of a folder of the data, by name, or the reason its listing fails, which `glob` would swallow,
    one outside the project's root included. A folder that does not exist is empty: a new project has no cards yet."""
    where, why = resolved(base, rel)
    if where is None:
        return [], why
    try:
        with os.scandir(where) as entries:
            return sorted((base / rel / entry.name for entry in entries if entry.name.endswith(".toml")
                           and not entry.name.startswith(".")), key=lambda p: p.name), None
    except FileNotFoundError:
        return [], None
    except OSError as why:
        return [], why.strerror or str(why)


def state_shape(state: dict, rel: str) -> list[Finding]:
    """What a state holds against its shape: each tick under the number of its step, and the closing."""
    found = []
    for key, tick in (state["done"] if fits(state.get("done"), "table") else {}).items():
        if not re.fullmatch(FORMS["number"], key):
            found.append(Finding("tick-not-number", rel, {"key": key}))
        elif not fits(tick, "table"):
            found.append(Finding("tick-not-table", rel, {"tick": key}))
        else:
            found += shape(tick, TICK, rel, {"tick": key})
    if fits(state.get("closed"), "table"):
        found += shape(state["closed"], CLOSING, rel, {"closed": ""})
    return found


def text(value: str) -> str:
    return json.dumps(value, ensure_ascii=False)


def texts(values: list[str]) -> str:
    return "[" + ", ".join(text(value) for value in values) + "]"


def tick_line(n: str, tick: dict) -> str:
    parts = [f"on = {text(tick['on'])}", f"by = {text(tick['by'])}", f"mark = {text(tick['mark'])}"]
    parts += ["found_ready = true"] if tick.get("found_ready") else []
    return f"{n} = {{ " + ", ".join(parts) + " }"


def state_text(state: dict) -> str:
    """A state in the one form the tool writes it: a tick is one line, in the order of the steps, so that ticking a step
    adds one line and touches no other, but for the `[done]` line the first tick writes above it."""
    done = state.get("done", {})
    out = ["[done]", *(tick_line(n, done[n]) for n in sorted(done, key=int))] if done else []
    if "closed" in state:
        shut = state["closed"]
        out += [""] if out else []
        out += ["[closed]", f"on = {text(shut['on'])}", f"by = {text(shut['by'])}",
                f"item_mark = {text(shut['item_mark'])}", f"commits = {texts(shut['commits'])}"]
        out += ["no_card = true"] if shut.get("no_card") and not done else []
    return "\n".join(out) + "\n"


def formed(state: dict) -> dict:
    """A copy of a state, to be written again: a `found_ready` that is false goes, as the tool writes only a true one."""
    own = copy.deepcopy(state)
    for tick in own.get("done", {}).values():
        if tick.get("found_ready") is False:
            del tick["found_ready"]
    return own


def unwritten(state: dict, rel: str) -> Finding | None:
    """Why a state cannot be written; none when it can. A record out of its form is refused before it reaches the disk,
    and so is a text that would not read back the same, such as one that cannot be encoded."""
    if found := state_shape(state, rel):
        return found[0]
    content = state_text(state)
    try:
        same = bool(content.encode("utf-8")) and tomllib.loads(content) == state
    except (UnicodeEncodeError, tomllib.TOMLDecodeError):
        same = False
    return None if same else Finding("state-not-read-back", rel)


def write(path: Path, content: str) -> None:
    """A file written whole or not at all: a reader never sees half of it. What stood at its `.partial` goes first (an
    `unlink` follows no link, and takes a hard link's name, not its file), and the copy is made anew, never through a
    link that appears there since."""
    path.parent.mkdir(parents=True, exist_ok=True)
    partial = path.with_name(path.name + ".partial")
    with contextlib.suppress(FileNotFoundError):
        partial.unlink()
    handle = os.open(partial, os.O_WRONLY | os.O_CREAT | os.O_EXCL | getattr(os, "O_NOFOLLOW", 0), 0o666)
    with os.fdopen(handle, "w", encoding="utf-8", newline="\n") as out:
        out.write(content)
    os.replace(partial, path)
