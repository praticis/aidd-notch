"""The pages, generated from the data: the map, one page per family, one per card, and where the work stands. A page is
a list of parts: text the generator writes, and values, the texts a person wrote in the TOML (a `V`). Keeping the two
apart is what lets a page be checked: it is the generator's skeleton with each value in its place."""
from __future__ import annotations

import os
from pathlib import Path

from aidd_notch.findings import Finding
from aidd_notch.model import VERIFIERS
from aidd_notch.state import by_kind, closed, next_step, progress, record, states, uncarded
from aidd_notch.store import NOT_REGULAR, Roadmap, opened

NOTE = "Page generated from {source}. Do not edit it: change the TOML and run `render`."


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


def standing(name: str, rm: Roadmap, st: dict, link: str) -> str:
    """An item's state in words, with the link to its card."""
    state, waits = st[name]
    card, rec = rm.cards.get(name), record(rm, name)
    words = {"done": lambda: f"done on {rec['closed']['on']}",
             "progress": lambda: "in progress, {} of {} steps".format(*progress(card, rec)),
             "ready": lambda: "can start", "waiting": lambda: f"waits for {', '.join(waits)}",
             "sketch": lambda: "a sketch: it has no end yet"}[state]()
    if state == "sketch":
        return words
    return f"{words} ([card]({link}cards/{name}.md))" if card else f"{words} (no card)"


def entries(label: str, values: list[str], file: str, place: dict, numbered: bool) -> list:
    """A list of the data under its label, one entry per line; numbered when an entry is cited by its number."""
    parts = [f"  - **{label}:**\n"]
    for n, entry in enumerate(values, 1):
        parts += [f"    {n}. " if numbered else "    - ", V(entry, file, {**place, "entry": str(n)}), "\n"]
    return parts


def item_parts(rm: Roadmap, item: dict, st: dict) -> list:
    """An item up to its end: its title, then when it is done, or what it lacks to have an end and its first step."""
    name = item["id"]
    file, at = rm.where[name], {"item": name}
    parts = [f"- [{'x' if st[name][0] == 'done' else ' '}] {name} ", V(item["title"], file, {**at, "key": "title"}), "\n"]
    if "done_when" in item:
        parts += entries("Done when", item["done_when"], file, {**at, "key": "done_when"}, numbered=True)
    if "sketch" in item:
        parts += entries("Sketch", item["sketch"], file, {**at, "key": "sketch"}, numbered=False)
    if "first_step" in item:
        parts += ["  - **First step:** ", V(item["first_step"], file, {**at, "key": "first_step"}), "\n"]
    return parts + item_rest(rm, item, st)


def item_rest(rm: Roadmap, item: dict, st: dict) -> list:
    """The rest of an item: who verifies it, what it depends on, what it leaves, its limit, its note and its state."""
    file, at = rm.where[item["id"]], {"item": item["id"]}
    parts = [f"  - **Verified by:** {VERIFIERS.get(item['verified_by'], item['verified_by'])}"]
    parts += [" (", V(item["verified_why"], file, {**at, "key": "verified_why"}), ")\n"] if "verified_why" in item else ["\n"]
    parts.append(f"  - **Depends on:** {', '.join(item['depends_on']) or 'nothing'}\n")
    for key, label in (("output", "Output"), ("not_to_do", "Not to do"), ("note", "Note")):
        if key in item:
            parts += [f"  - **{label}:** ", V(item[key], file, {**at, "key": key}), "\n"]
    return parts + [f"  - **State:** {standing(item['id'], rm, st, '../')}\n"]


def about(rm: Roadmap, table: dict, at: dict) -> list:
    """The quoted lines above a page's note: its `about`, when it has one, and the empty line that parts the two."""
    return [V(table["about"], rm.layout.map_file, {**at, "key": "about"}), "\n>\n> "] if "about" in table else []


def family_page(rm: Roadmap, meta: dict, items: list[dict], st: dict) -> list:
    at = {"family": meta["file"]}
    parts = ["# ", V(meta["title"], rm.layout.map_file, {**at, "key": "title"}), "\n\n> ", *about(rm, meta, at),
             NOTE.format(source=f"`{rm.layout.roadmap}/{meta['file']}.toml`, the cards and the state"), "\n\n"]
    for item in items:
        parts += item_parts(rm, item, st)
    return parts


def step_parts(n: int, step: dict, tick: dict | None, at: str, kept: str) -> list:
    parts = [f"- [{'x' if tick else ' '}] **{n}.** ", V(step["do"], at, {"step": str(n), "key": "do"}),
             f" **Proof:** {code(step['proof'])}"]
    for k, term in enumerate(step.get("proof_has", []), 1):
        parts += [", holding " if k == 1 else ", ",
                  V(term, at, {"step": str(n), "key": "proof_has", "entry": str(k)}, code=True)]
    parts.append(".\n")
    if tick:
        parts += [f"  - done on {tick['on']} by ", V(tick["by"], kept, {"tick": str(n), "key": "by"}),
                  ", found ready\n" if tick.get("found_ready") else "\n"]
    return parts


def card_page(rm: Roadmap, name: str, card: dict, st: dict) -> list:
    item, at, kept, rec = rm.items[name], f"{rm.layout.cards}/{name}.toml", f"{rm.layout.state}/{name}.toml", record(rm, name)
    parts = [f"# Execution card: {name} · ", V(item["title"], rm.where[name], {"item": name, "key": "title"}), "\n\n> ",
             NOTE.format(source=f"`{at}` and `{kept}`"), " Whoever executes ticks a step with the command `step`.\n\n",
             f"- **Item:** `{rm.where[name]}`, {name} @ `{card['item_mark']}` ([its family](../roadmap/{family_of(rm, name)}.md))\n",
             "- **Executed by:** ", V(card["executes"], at, {"key": "executes"}), "\n",
             f"- **Depends on:** {', '.join(item['depends_on']) or 'nothing'}\n",
             f"- **Repositories touched:** {code(card['repos'])}\n",
             f"- **Steps:** {'in order' if card['ordered'] else 'in any order'}\n",
             f"- **State:** {standing(name, rm, st, '../').split(' (')[0]}\n"]
    if card.get("read"):
        parts.append("\n## Read first\n\n")
        parts += [f"- `{read['path']}` @ `{read['mark']}`\n" for read in card["read"]]
    parts.append("\n## Steps\n\n")
    for n, step in enumerate(card["step"], 1):
        parts += step_parts(n, step, rec["done"].get(str(n)), at, kept)
    for key, title in (("do_not", "Do not"), ("stop_if", "Stop and tell the author if")):
        if card.get(key):
            parts.append(f"\n## {title}\n\n")
            for k, line in enumerate(card[key], 1):
                parts += ["- ", V(line, at, {"key": key, "entry": str(k)}), "\n"]
    parts.append("\n## Closing\n\n")
    if closed(card, rec):
        shut = rec["closed"]
        parts += ["- [x] Closed by ", V(shut["by"], kept, {"closed": "", "key": "by"}),
                  f" on {shut['on']} (commits: {code(shut['commits'])})\n"]
    else:
        parts.append("- [ ] Open. Closing is the author's, with one commit per repository touched.\n")
    return parts


def map_page(rm: Roadmap, st: dict) -> list:
    parts = ["# ", V(rm.map["title"], rm.layout.map_file, {"key": "title"}), "\n\n> ", *about(rm, rm.map, {}),
             NOTE.format(source=f"`{rm.layout.map_file}`"), "\n\nWhere the work stands: [STANDING.md](STANDING.md).\n\n",
             "## The families\n\n"]
    for meta, items in rm.families:
        done = sum(st[item["id"]][0] == "done" for item in items)
        at = {"family": meta["file"]}
        parts += ["- [", V(meta["title"], rm.layout.map_file, {**at, "key": "title"}), f"](roadmap/{meta['file']}.md)",
                  *([": ", V(meta["about"], rm.layout.map_file, {**at, "key": "about"})] if "about" in meta else []),
                  f" *({len(items)} items, {done} done)*\n"]
    if rm.map.get("left"):
        parts.append("\n## What left this roadmap\n\n")
        for row in rm.map["left"]:
            parts += [f"- **{row['id']}**, ", V(row["was"], rm.layout.map_file, {"left": row["id"], "key": "was"}), ": ",
                      V(row["went"], rm.layout.map_file, {"left": row["id"], "key": "went"}), "\n"]
    return parts


def standing_page(rm: Roadmap, st: dict) -> list:
    names = by_kind(st)
    parts = ["# Where the work stands\n\n> Page generated from the TOML of the roadmap, the cards and the state. Do not "
             "edit it: change the TOML and run `render`. It is what the command `status` prints.\n\n",
             f"- **Done:** {', '.join(names['done']) or 'none'}\n",
             "- **In progress:**" + ("\n" if names["progress"] else " none\n")]
    for name in names["progress"]:
        card, rec = rm.cards[name], record(rm, name)
        following = next_step(card, rec)
        parts.append("  - [{}](cards/{}.md), {} of {} steps; ".format(name, name, *progress(card, rec)))
        parts += [f"next step: **{following[0]}.** ",
                  V(following[1]["do"], f"{rm.layout.cards}/{name}.toml", {"step": str(following[0]), "key": "do"}), "\n"] \
            if following else ["every step done: the author has yet to close it\n"]
    ready = [f"{name} ({'with' if name in rm.cards else 'without'} a card)" for name in names["ready"]]
    waiting = [f"{name} ← {', '.join(st[name][1])}" for name in names["waiting"]]
    parts += [f"- **Can start:** {', '.join(ready) or 'none'}\n", f"- **Waiting:** {'; '.join(waiting) or 'none'}\n",
              f"- **Sketches:** {', '.join(names['sketch']) or 'none'}\n",
              f"- **No card:** {', '.join(uncarded(rm, st)) or 'none'}\n"]
    return parts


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
    the data, or one that no data generates; and a folder of the pages that cannot be listed."""
    found = []
    for path, parts in pages.items():
        text, why = opened(rm.root / path)
        if text is None and why in (None, NOT_REGULAR):
            found.append(Finding("page-missing", path))
        elif text != markdown(parts):
            found.append(Finding("page-stale", path))
    files, unlisted = walked(rm.root, rm.layout.pages)
    return found + [Finding("page-extra", path) for path in sorted(set(files) - set(pages))] + unlisted


def walked(root: Path, folder: str) -> tuple[list[str], list[Finding]]:
    """The files under a folder, by their path from the root, and each folder of it that cannot be listed. A folder
    that does not exist is empty: a new project has no pages yet. A name that starts with a dot (a `.DS_Store` the
    Finder leaves, an editor's swap copy, the `._` copy macOS writes on exFAT or SMB) is never a page, nor named."""
    files, unlisted = [], []

    def error(why: OSError) -> None:
        if not isinstance(why, FileNotFoundError):
            unlisted.append(Finding("pages-folder-unreadable", Path(why.filename).relative_to(root).as_posix(),
                                    params={"detail": why.strerror or str(why)}))
    for top, folders, names in os.walk(root / folder, onerror=error):
        folders[:] = [name for name in folders if not name.startswith(".")]
        files += [(Path(top) / name).relative_to(root).as_posix() for name in names
                  if not name.startswith(".") and (Path(top) / name).is_file()]
    return files, unlisted
