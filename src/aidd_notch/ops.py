"""What can be asked of a project: check it, say where the work stands, write its pages, tick a step, close an item, say
what a range adds after a closing. The command line calls only this module, and only this module writes. A tick and a
closing go to the item's state file; no command writes a card."""
from __future__ import annotations

import datetime
import tempfile
from pathlib import Path

from aidd_notch import page_check, paths, render as renderer, repos, rules
from aidd_notch.closings import Judged, judge, sides
from aidd_notch.marks import mark, step_mark, text_mark
from aidd_notch.pages import build, markdown, stale
from aidd_notch.state import bare, owners, progress, record, shifted, standing
from aidd_notch.findings import Finding
from aidd_notch.lock import locked
from aidd_notch.reach import rooted, split
from aidd_notch.store import Refused, Roadmap, formed, opened, state_text, unwritten, write


def closings(root: Path, span: str) -> Judged:
    """What a range `A..B` adds after the commit a closing of its own names. It reads no file of the project: git answers
    for all of them, in a folder apart that is gone at the end, and is never made inside the project."""
    base, head = sides(root, span)
    try:
        if any(Path(tempfile.gettempdir()).resolve().is_relative_to(one.resolve()) for one in (root, repos.home(root))):
            raise Refused("nothing is judged: the only temporary folder is inside the project, where nothing is written")
        with tempfile.TemporaryDirectory() as folder:
            if (store := repos.aside(root, Path(folder))) is None:
                raise Refused("nothing is judged: git did not make a repository in a temporary folder")
            (Path(folder) / "objects" / "info" / "alternates").write_bytes(store + b"\n")
            return judge(root, Path(folder), base, head)
    except OSError as error:
        raise Refused(f"nothing is judged: there is no temporary folder ({error})") from None


def sound(root: Path) -> Roadmap:
    """The project, when every file has its shape."""
    rm = Roadmap(root)
    if rm.found:
        raise Refused("the data is not in shape: run `check` and fix what it finds first")
    return rm


def check(root: Path) -> tuple[Roadmap, list[Finding], int | None]:
    """The project, its findings, and how many pages were checked: none when the data's shape kept them from it."""
    rm = Roadmap(root)
    if rm.found:
        return rm, rm.found, None
    found = rules.check(rm)
    pages = build(rm)
    way = paths.in_the_way(rm, list(pages))
    found += paths.unsaid(stale(rm, pages), way) + way
    if why := renderer.unready():
        raise Refused(why)
    for path, parts in pages.items():
        found += page_check.check_page(path, parts)
    return rm, found, len(pages)


def status(root: Path) -> list[str]:
    return standing(sound(root))


def render(root: Path) -> int:
    """Writes every page again from the data, under the lock; how many."""
    with locked(root):
        return write_pages(root)


def write_pages(root: Path) -> int:
    """The pages written again, by a write that already holds the lock: the leftovers of a page's form go first, then
    each page by its `.partial`, then the folders of the pages left empty. Nothing else in the folder is touched."""
    rm = sound(root)
    pages = build(rm)
    for path in guard(rm, pages):
        delete(path)
    for path, parts in pages.items():
        write(root / path, markdown(parts))
    for name in paths.FORMS:
        folder = root / rm.layout.pages / name
        if name and folder.is_dir() and not any(folder.iterdir()):
            folder.rmdir()
    return len(pages)


def guard(rm: Roadmap, pages: dict) -> list[Path]:
    """Before a write writes anything, the state included: refused when something stands in its way, or a folder of
    the pages cannot be listed; else the leftovers `render` deletes."""
    gone, unlisted = paths.leftovers(rm, list(pages))
    if found := (way := paths.in_the_way(rm, list(pages))) + paths.unsaid(unlisted, way):
        raise Refused("nothing is written: something stands in the way of the pages or of the state:", found)
    return gone


def delete(path: Path) -> None:
    path.unlink()


def marks(root: Path) -> list[str]:
    rm = sound(root)
    lines = [f"{name} @ {mark(item)}  ({rm.where[name]})" for name, item in rm.items.items()]
    for path in sorted({read["path"] for card in rm.cards.values() for read in card.get("read", [])}):
        text, why = opened(root, path)
        lines.append(f"{path} @ {text_mark(text) if text is not None else why or 'does not exist'}")
    return lines


def judged(rm: Roadmap, name: str, own: dict, only: int | None = None, on: str | None = None) -> None:
    """The change, made in memory, judged before the disk: refused when the state would not be in shape or would not
    read back the same, when the date given is after today, and when the item would be left with a finding. The date is
    judged only here, by the machine's clock: `check` answers the same in every time zone."""
    if why := unwritten(own, f"{rm.layout.state}/{name}.toml"):
        raise Refused(f"the state of {name} would not be written:", [why], inline=True)
    if on is not None and on > today():
        raise Refused(f"the date {on} is in the future: today is {today()}")
    rm.states[name] = own
    refuse(name, rules.item_findings(rm, name, only))


def refuse(name: str, found: list) -> None:
    if found:
        raise Refused(f"{name} would be left with a finding, so nothing is written:", found)


def named(rm: Roadmap, name: str, card: dict | None, commits: list[str], kept: list[str]) -> None:
    """The commits given to a closing, by the data: each of a repository of the card, when there is one, and that
    repository somewhere: with more than one, `notch.toml` says where each is, also for the commits kept."""
    names = card["repos"] if card else owners(commits)
    why = [Finding("commit-elsewhere", params={"commit": commit, "repos": names})
           for commit, repo in zip(commits, owners(commits)) if repo not in names]
    if not why and card and not rm.settings.repos and len(set(names)) > 1:
        why = [Finding("commit-many-repositories", params={"commit": commit}) for commit in commits or kept]
    unwritable(name, why)


def asked(rm: Roadmap, name: str, card: dict | None, now: list[str], given: list[str], before: list[str],
          renewed: frozenset[int]) -> None:
    """Git, last, as a data error comes before an error of the machine: of the commits a closing leaves in the record,
    each one given is found by its repository's git, and so is each one a proof is read in; and they hold the proofs."""
    places, first = dict(rm.settings.repos), rooted(rm.settings.repos)
    # One commit of the root's repository, left as it was, still attests the steps left as they were. Of any other, and
    # of more than one, which tree answers for a proof is what `notch.toml` says today: each step is read again. With
    # none declared, there is only one.
    kept = hashes(now) == hashes(before) and (not places or owners(now) == [first])
    steps = {n: step for n, step in enumerate(card["step"], 1) if n in renewed or not kept} if card else {}
    read = {split(proof)[0] or first for step in steps.values() for proof in step["proof"]}
    sought = [commit for commit, repo in zip(now, owners(now))
              if commit in given or read and (not places or repo in read)]
    unwritable(name, repos.unfound(rm.root, places, sought) or repos.lacking(rm.root, places, first, steps, now))


def hashes(commits: list[str]) -> list[str]:
    return [commit.split("@", 1)[1] for commit in commits]


def unwritable(name: str, why: list[Finding]) -> None:
    if why:
        raise Refused(f"the closing of {name} is not written:", why)


def save(rm: Roadmap, name: str, state: dict) -> None:
    """Writes an item's state, judged already, and the pages."""
    write(rm.root / f"{rm.layout.state}/{name}.toml", state_text(state))
    write_pages(rm.root)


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
        guard(rm, build(rm))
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
        judged(rm, name, own, n if again else None, on)
        kept_out(rm, name, n, card["step"][n - 1]["proof"])
        save(rm, name, own)
        return card["step"][n - 1]["proof"]


def kept_out(rm: Roadmap, name: str, n: int, proofs: list[str]) -> None:
    """Refused for a proof that git ignores: no commit would hold it, and the step would stop its item's closing."""
    places = dict(rm.settings.repos)
    if why := [Finding("proof-ignored", params={"path": proof}) for proof, (repo, path) in zip(proofs, map(split, proofs))
               if repos.ignored(rm.root, places.get(repo, "."), path)]:
        raise Refused(f"step {n} of {name} is not ticked:", why)


def unclosable(name: str, card: dict | None, rec: dict, asked: tuple) -> str | None:
    """Why an item cannot be closed as asked; none when it can. What the item's state allows comes first, a step moved
    before a step left open, then the flags. A closing again keeps who closed and when. A flag given is never taken as
    left out, even empty: its value is judged with the rest of the closing."""
    by, on, commits, again, no_card = asked
    ticked = card is not None and progress(card, rec)[0] == progress(card, rec)[1]
    alone = card is None and not rec["done"]
    moved = unshifted(name, card, rec) if again else None
    why = [(again and "closed" not in rec, f"{name} is not closed: close it without --again"),
           (not again and "closed" in rec, f"{name} is closed: settle a change with --again"),
           (moved, moved),
           (again and no_card, "`close --again` keeps that an item closed with no card: give no --no-card"),
           (no_card and card is not None, f"{name} has a card: close it without --no-card"),
           (card is not None and bare(rec), f"{name} was closed with no card, and has one now: run `check`"),
           (alone and not (no_card or again),
            f"{name} has no card with every step ticked: `--no-card` closes an item with none"),
           (not ticked and not alone, f"{name} has no card with every step ticked"),
           (again and (by is not None or on is not None), "`close --again` keeps who closed and when: give no --by or --on"),
           (not again and by is None, "`close` needs --by, unless it is --again"),
           (not again and not commits, "`close` needs a --commit, one for each repository touched")]
    return next((text for fails, text in why if fails), None)


def remarked(card: dict | None, own: dict) -> frozenset[int]:
    """Gives each tick the mark of what its step says now; the steps whose mark changed, whose proof is read again. An item
    closed with no card has no tick."""
    renewed = set()
    for n, tick in own.get("done", {}).items():
        if int(n) <= len(card["step"]) and tick["mark"] != (now := step_mark(card["step"][int(n) - 1])):
            tick["mark"] = now
            renewed.add(int(n))
    return frozenset(renewed)


def close(root: Path, name: str, by: str | None, on: str | None, commits: list[str], again: bool = False,
          no_card: bool = False) -> None:
    """Closes an item whose card has every step ticked, or, when it is asked so, one with no card. Closing again records
    the item and its steps as they are now, and keeps when and by whom it was closed, and its commits unless new ones
    are given. A first closing judges the item as it stands, open, by the files on the disk too; a closing again judges
    only the record it leaves, by its commits, so that it can settle an edit after those files moved on."""
    with locked(root):
        rm = sound(root)
        guard(rm, build(rm))
        card, rec = rm.cards.get(name), record(rm, name)
        if why := unclosable(name, card, rec, (by, on, commits, again, no_card)):
            raise Refused(why)
        if not again:
            refuse(name, rules.item_findings(rm, name))
        if name not in rm.items:
            raise Refused(f"{name} is no item: a closing records its item's mark")
        before = rec["closed"]["commits"] if again else []
        named(rm, name, card, commits, before)
        own = formed(rm.states.get(name, {}))
        renewed = remarked(card, own) if again else frozenset()
        kept = rec["closed"] if again else {"on": today() if on is None else on, "by": by}
        own["closed"] = {"on": kept["on"], "by": kept["by"], "item_mark": mark(rm.items[name]),
                         "commits": commits or before} | ({"no_card": True} if no_card or bare(rec) else {})
        judged(rm, name, own, on=on)
        asked(rm, name, card, own["closed"]["commits"], commits, before, renewed)
        save(rm, name, own)
