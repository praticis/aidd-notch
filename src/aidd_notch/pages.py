"""The pages, generated from the data: the map, one page per family, one per card, and where the work stands. A page is
a list of parts: text the generator writes, and values, the texts a person wrote in the TOML (a `V`). Keeping the two
apart is what lets a page be checked: it is the generator's skeleton with each value in its place."""
from __future__ import annotations

import os
from pathlib import Path

from aidd_notch.findings import Finding
from aidd_notch.labels import LABELS, SLOT
from aidd_notch.model import VERIFIERS
from aidd_notch.paths import goes, regular
from aidd_notch.state import by_kind, closed, next_step, progress, record, states, uncarded
from aidd_notch.store import NOT_REGULAR, Roadmap, opened, resolved

class L(str):
    """A label in its place: the generator's text, the project's or the English, with its slots filled. It is written
    as text and checked as the skeleton; its key and its fills name its place, for the tests' sweep of every place."""

    def __new__(cls, text: str, key: str, fills: dict):
        part = super().__new__(cls, text)
        part.key, part.fills = key, fills
        return part


def label(rm: Roadmap, key: str, **fills) -> L:
    """A key's label, the project's or the English, its slots filled by name with a count, a date or ids: never with
    `str.format`, and never with a text a person wrote."""
    text = dict(rm.settings.labels).get(key, LABELS[key])
    return L(SLOT.sub(lambda m: str(fills[m.group(1)]), text), key, fills)


def note(rm: Roadmap, *source) -> list:
    """The note above a page: where it is generated from, and that it is not edited."""
    return [label(rm, "generated_from"), " ", *source, ". ", label(rm, "do_not_edit"), " `render`."]


class V:
    """A value copied from the data into a page; its file and its place there name it in a finding. The shape of the
    data keeps a value to one line, so it goes into the page as it is. A value drawn as code (a proof term) is kept as
    written, its ends included: the proof looks for it character for character, and the page must show that same text."""

    def __init__(self, text: str, file: str, place: dict, code: bool = False):
        self.text, self.file, self.place, self.code = text if code else text.strip(), file, place, code

    def markdown(self) -> str:
        return f"`{self.text}`" if self.code else self.text


def markdown(parts: list) -> str:
    return "".join(part if isinstance(part, str) else part.markdown() for part in parts)


def code(names: list[str]) -> str:
    return ", ".join(f"`{name}`" for name in names)


def family_of(rm: Roadmap, name: str) -> str:
    return rm.where[name][len(rm.layout.roadmap) + 1:-len(".toml")]


def words(name: str, rm: Roadmap, st: dict) -> L:
    """An item's state in words."""
    state, waits = st[name]
    card, rec = rm.cards.get(name), record(rm, name)
    if state == "done":
        return label(rm, "done_on", date=rec["closed"]["on"])
    if state == "progress":
        done, total = progress(card, rec)
        return label(rm, "in_progress", done=done, total=total)
    if state == "waiting":
        return label(rm, "waits_for", deps=", ".join(waits))
    return label(rm, {"ready": "can_start", "sketch": "a_sketch"}[state])


def standing(name: str, rm: Roadmap, st: dict, link: str) -> list:
    """An item's state in words, with the link to its card."""
    said = words(name, rm, st)
    if st[name][0] == "sketch":
        return [said]
    if rm.cards.get(name):
        return [said, " ([", label(rm, "card"), f"]({link}cards/{name}.md))"]
    return [said, " (", label(rm, "no_card"), ")"]


def entries(rm: Roadmap, key: str, values: list[str], file: str, place: dict, numbered: bool) -> list:
    """A list of the data under its label, one entry per line; numbered when an entry is cited by its number."""
    parts = ["  - **", label(rm, key), ":**\n"]
    for n, entry in enumerate(values, 1):
        parts += [f"    {n}. " if numbered else "    - ", V(entry, file, {**place, "entry": str(n)}), "\n"]
    return parts


def item_parts(rm: Roadmap, item: dict, st: dict) -> list:
    """An item up to its end: its title, then when it is done, or what it lacks to have an end and its first step."""
    name = item["id"]
    file, at = rm.where[name], {"item": name}
    parts = [f"- [{'x' if st[name][0] == 'done' else ' '}] {name} ", V(item["title"], file, {**at, "key": "title"}), "\n"]
    if "done_when" in item:
        parts += entries(rm, "done_when", item["done_when"], file, {**at, "key": "done_when"}, numbered=True)
    if "sketch" in item:
        parts += entries(rm, "sketch", item["sketch"], file, {**at, "key": "sketch"}, numbered=False)
    if "first_step" in item:
        parts += ["  - **", label(rm, "first_step"), ":** ", V(item["first_step"], file, {**at, "key": "first_step"}), "\n"]
    return parts + item_rest(rm, item, st)


def item_rest(rm: Roadmap, item: dict, st: dict) -> list:
    """The rest of an item: who verifies it, what it depends on, what it leaves, its limit, its note and its state."""
    file, at = rm.where[item["id"]], {"item": item["id"]}
    who = item["verified_by"]
    parts = ["  - **", label(rm, "verified_by"), ":** ", label(rm, VERIFIERS[who]) if who in VERIFIERS else who]
    parts += [" (", V(item["verified_why"], file, {**at, "key": "verified_why"}), ")\n"] if "verified_why" in item else ["\n"]
    parts += ["  - **", label(rm, "depends_on"), ":** ", ", ".join(item["depends_on"]) or label(rm, "nothing"), "\n"]
    for key in ("output", "not_to_do", "note"):
        if key in item:
            parts += ["  - **", label(rm, key), ":** ", V(item[key], file, {**at, "key": key}), "\n"]
    return parts + ["  - **", label(rm, "state"), ":** ", *standing(item["id"], rm, st, "../"), "\n"]


def about(rm: Roadmap, table: dict, at: dict) -> list:
    """The quoted lines above a page's note: its `about`, when it has one, and the empty line that parts the two."""
    return [V(table["about"], rm.layout.map_file, {**at, "key": "about"}), "\n>\n> "] if "about" in table else []


def family_page(rm: Roadmap, meta: dict, items: list[dict], st: dict) -> list:
    at = {"family": meta["file"]}
    parts = ["# ", V(meta["title"], rm.layout.map_file, {**at, "key": "title"}), "\n\n> ", *about(rm, meta, at),
             *note(rm, f"`{rm.layout.roadmap}/{meta['file']}.toml`, ", label(rm, "the_cards_and_the_state")), "\n\n"]
    for item in items:
        parts += item_parts(rm, item, st)
    return parts


def step_parts(rm: Roadmap, n: int, step: dict, tick: dict | None, at: str, kept: str) -> list:
    parts = [f"- [{'x' if tick else ' '}] **{n}.** ", V(step["do"], at, {"step": str(n), "key": "do"}),
             " **", label(rm, "proof"), f":** {code(step['proof'])}"]
    for k, term in enumerate(step.get("proof_has", []), 1):
        parts += [", ", label(rm, "holding"), " "] if k == 1 else [", "]
        parts.append(V(term, at, {"step": str(n), "key": "proof_has", "entry": str(k)}, code=True))
    parts.append(".\n")
    if tick:
        parts += ["  - ", label(rm, "done_on_by", date=tick["on"]), " ", V(tick["by"], kept, {"tick": str(n), "key": "by"}),
                  *([", ", label(rm, "found_ready"), "\n"] if tick.get("found_ready") else ["\n"])]
    return parts


def card_head(rm: Roadmap, name: str, card: dict, st: dict) -> list:
    """A card's title, its note, and what it says of its item: where it is, who executes it, and its state."""
    item, at, kept = rm.items[name], f"{rm.layout.cards}/{name}.toml", f"{rm.layout.state}/{name}.toml"
    return ["# ", label(rm, "execution_card"), f": {name} · ", V(item["title"], rm.where[name], {"item": name, "key": "title"}),
            "\n\n> ", *note(rm, f"`{at}` ", label(rm, "and"), f" `{kept}`"), " ", label(rm, "whoever_ticks"), " `step`.\n\n",
            "- **", label(rm, "item"), f":** `{rm.where[name]}`, {name} @ `{card['item_mark']}` ([", label(rm, "its_family"),
            f"](../roadmap/{family_of(rm, name)}.md))\n",
            "- **", label(rm, "executed_by"), ":** ", V(card["executes"], at, {"key": "executes"}), "\n",
            "- **", label(rm, "depends_on"), ":** ", ", ".join(item["depends_on"]) or label(rm, "nothing"), "\n",
            "- **", label(rm, "repositories_touched"), f":** {code(card['repos'])}\n",
            "- **", label(rm, "steps"), ":** ", label(rm, "in_order" if card["ordered"] else "in_any_order"), "\n",
            "- **", label(rm, "state"), ":** ", words(name, rm, st), "\n"]


def card_page(rm: Roadmap, name: str, card: dict, st: dict) -> list:
    at, kept, rec = f"{rm.layout.cards}/{name}.toml", f"{rm.layout.state}/{name}.toml", record(rm, name)
    parts = card_head(rm, name, card, st)
    if card.get("read"):
        parts += ["\n## ", label(rm, "read_first"), "\n\n"]
        parts += [f"- `{read['path']}` @ `{read['mark']}`\n" for read in card["read"]]
    parts += ["\n## ", label(rm, "steps"), "\n\n"]
    for n, step in enumerate(card["step"], 1):
        parts += step_parts(rm, n, step, rec["done"].get(str(n)), at, kept)
    for key in ("do_not", "stop_if"):
        if card.get(key):
            parts += ["\n## ", label(rm, key), "\n\n"]
            for k, line in enumerate(card[key], 1):
                parts += ["- ", V(line, at, {"key": key, "entry": str(k)}), "\n"]
    parts += ["\n## ", label(rm, "closing"), "\n\n"]
    if closed(card, rec):
        shut = rec["closed"]
        parts += ["- [x] ", label(rm, "closed_by"), " ", V(shut["by"], kept, {"closed": "", "key": "by"}), " ",
                  label(rm, "on_date", date=shut["on"]), " (", label(rm, "commits"), f": {code(shut['commits'])})\n"]
    else:
        parts += ["- [ ] ", label(rm, "open"), "\n"]
    return parts


def map_page(rm: Roadmap, st: dict) -> list:
    parts = ["# ", V(rm.map["title"], rm.layout.map_file, {"key": "title"}), "\n\n> ", *about(rm, rm.map, {}),
             *note(rm, f"`{rm.layout.map_file}`"), "\n\n", label(rm, "where_the_work_stands"),
             ": [STANDING.md](STANDING.md).\n\n## ", label(rm, "the_families"), "\n\n"]
    for meta, items in rm.families:
        done = sum(st[item["id"]][0] == "done" for item in items)
        at = {"family": meta["file"]}
        parts += ["- [", V(meta["title"], rm.layout.map_file, {**at, "key": "title"}), f"](roadmap/{meta['file']}.md)",
                  *([": ", V(meta["about"], rm.layout.map_file, {**at, "key": "about"})] if "about" in meta else []),
                  " *(", label(rm, "items_done", n=len(items), done=done), ")*\n"]
    if rm.map.get("left"):
        parts += ["\n## ", label(rm, "what_left"), "\n\n"]
        for row in rm.map["left"]:
            parts += [f"- **{row['id']}**, ", V(row["was"], rm.layout.map_file, {"left": row["id"], "key": "was"}), ": ",
                      V(row["went"], rm.layout.map_file, {"left": row["id"], "key": "went"}), "\n"]
    return parts


def listed(rm: Roadmap, key: str, names: list, separator: str = ", ") -> list:
    """A line of where the work stands: its label, and its entries, or the label of none."""
    parts = ["- **", label(rm, key), ":** "]
    for k, name in enumerate(names):
        parts += ([separator] if k else []) + (name if isinstance(name, list) else [name])
    return parts + ([] if names else [label(rm, "none")]) + ["\n"]


def standing_page(rm: Roadmap, st: dict) -> list:
    names = by_kind(st)
    parts = ["# ", label(rm, "where_the_work_stands"), "\n\n> ", *note(rm, label(rm, "all_the_toml")), " ",
             label(rm, "it_is_what"), " `status` ", label(rm, "prints"), ".\n\n", *listed(rm, "done", names["done"]),
             "- **", label(rm, "in_progress_title"), ":**", *(["\n"] if names["progress"] else [" ", label(rm, "none"), "\n"])]
    for name in names["progress"]:
        card, rec = rm.cards[name], record(rm, name)
        following = next_step(card, rec)
        done, total = progress(card, rec)
        parts += [f"  - [{name}](cards/{name}.md), ", label(rm, "of_steps", done=done, total=total), "; "]
        parts += [label(rm, "next_step"), f": **{following[0]}.** ",
                  V(following[1]["do"], f"{rm.layout.cards}/{name}.toml", {"step": str(following[0]), "key": "do"}), "\n"] \
            if following else [label(rm, "every_step_done"), "\n"]
    ready = [[f"{name} (", label(rm, "with_a_card" if name in rm.cards else "without_a_card"), ")"] for name in names["ready"]]
    waiting = [f"{name} ← {', '.join(st[name][1])}" for name in names["waiting"]]
    return parts + listed(rm, "can_start_title", ready) + listed(rm, "waiting", waiting, "; ") + \
        listed(rm, "sketches", names["sketch"]) + listed(rm, "no_card_title", uncarded(rm, st))


def build(rm: Roadmap) -> dict[str, list]:
    """Every generated page, by its path."""
    st = states(rm)
    folder = rm.layout.pages
    pages = {f"{folder}/ROADMAP.md": map_page(rm, st), f"{folder}/STANDING.md": standing_page(rm, st)}
    for meta, items in rm.families:
        pages[f"{folder}/roadmap/{meta['file']}.md"] = family_page(rm, meta, items, st)
    for name, card in rm.cards.items():
        if name in rm.items:
            pages[f"{folder}/cards/{name}.md"] = card_page(rm, name, card, st)
    return pages


def stale(rm: Roadmap, pages: dict[str, list]) -> list[Finding]:
    """A page that is not what the data generates now: missing, edited by hand, unreadable, left behind by a change of
    the data, or one that no data generates, which `render` deletes; a file there that is no page, which it keeps; and
    a folder of the pages that cannot be listed."""
    found = []
    for path, parts in pages.items():
        text, why = opened(rm.root, path)
        if text is None and why in (None, NOT_REGULAR):
            found.append(Finding("page-missing", path))
        elif text != markdown(parts):
            found.append(Finding("page-stale", path))
    files, unlisted = walked(rm.root, rm.layout.pages)
    return found + [Finding("page-extra" if goes(rm.root, rm.layout.pages, path) else "file-not-page", path)
                    for path in sorted(set(files) - set(pages))] + [f for f in unlisted if f.file not in pages]


def walked(root: Path, folder: str) -> tuple[list[str], list[Finding]]:
    """The files under a folder, by their path from the root, and each folder of it that cannot be listed, and each
    entry that cannot be told a file or not. A folder that does not exist is empty: a new project has no pages yet; a
    file in a folder's place is said once, as what stands in a write's way, as is the folder itself when it resolves
    outside the root. A name that starts with a dot (a `.DS_Store` the Finder leaves, an editor's swap copy, the `._`
    copy macOS writes on exFAT or SMB) is never a page, nor named. Each folder goes by name, its entries before its
    folders, and no link is walked into."""
    files, unlisted, stack = [], [], [folder]
    if resolved(root, folder)[0] is None:
        return files, unlisted
    while stack:
        rel = stack.pop()
        names, folders, why = scanned(root, rel)
        if why:
            unlisted.append(Finding("pages-folder-unreadable", rel, params={"detail": why}))
        found, untold = regular(root, [f"{rel}/{name}" for name in names])
        files += found
        unlisted += untold
        stack += [f"{rel}/{name}" for name in reversed(folders)]
    return files, unlisted


def scanned(root: Path, rel: str) -> tuple[list[str], list[str], str | None]:
    """The names in a folder of the pages, but a dot's, by name: the entries, and the folders to walk into, which a link
    never is, nor a folder that resolves outside the root (a junction on Windows); or why its listing fails.
    One that does not exist, or a file in its place, holds nothing."""
    try:
        with os.scandir(root / rel) as listing:
            seen = sorted((entry for entry in listing if not entry.name.startswith(".")), key=lambda entry: entry.name)
    except (FileNotFoundError, NotADirectoryError):
        return [], [], None
    except OSError as why:
        return [], [], why.strerror or str(why)
    folders = [entry.name for entry in seen if inward(root, f"{rel}/{entry.name}", entry)]
    return [entry.name for entry in seen if entry.name not in folders], folders, None


def inward(root: Path, rel: str, entry: os.DirEntry) -> bool:
    """Whether an entry is a folder to walk into: a real one, not a link, that stays in the root."""
    try:
        return entry.is_dir(follow_symlinks=False) and resolved(root, rel)[0] is not None
    except OSError:
        return False
