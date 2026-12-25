"""The command line. The data are the TOML files of roadmap/ and cards/, and the state of state/, which only `step` and
`close` write; the pages of pages/ are generated. Those are the folders by default: a project's notch.toml may give
others.

    aidd-notch check [--json]        the data, the cards and the pages; exit 1 with a finding; --json: as data
    aidd-notch status                where the work stands
    aidd-notch render                writes the pages again from the data
    aidd-notch watch                 writes the pages again whenever a file of the data is saved
    aidd-notch marks                 the mark of each item and of each file a card tells to read
    aidd-notch step ID N --by WHO    ticks step N of ID's card in state/ID.toml, and writes the pages again
    aidd-notch step ID N --again --by WHO      ticks again a step of an open item edited after its tick
    aidd-notch close ID --by WHO --commit REPO@HASH [--commit ...]
    aidd-notch close ID --no-card --by WHO --commit REPO@HASH [--commit ...]  closes an item that has no card
    aidd-notch close ID --again [--commit ...]  records an item or a step edited after closing; keeps when and by whom
    aidd-notch closings A..B [--json]   what a range adds after the commit that a closing it writes names; exit 1 with a finding

Exit 0 with nothing to say, 1 with a finding, 2 when what was asked could not be done, 3 when a failure no one
foresaw stopped it.
"""
from __future__ import annotations

import argparse
import datetime
import json
import os
import sys
import time
import traceback
from pathlib import Path

from aidd_notch import ops
from aidd_notch.findings import say
from aidd_notch.lock import Busy, stands
from aidd_notch.store import SETTINGS, resolved, settings

# Set when the reader of stdout closed its end: what is left to say goes nowhere, and `watch` stops.
GONE: list[bool] = []


def out(*lines: str) -> None:
    """Writes lines to stdout. A reader that closed its end (`check | head`) is no failure: stdout is pointed at
    /dev/null, as Python's documentation says to, and the command goes on to its own exit."""
    try:
        print(*lines, sep="\n", flush=True)
    except BrokenPipeError:
        os.dup2(os.open(os.devnull, os.O_WRONLY), sys.stdout.fileno())
        GONE.append(True)


def check(root: Path, as_json: bool = False) -> int:
    rm, found, pages = ops.check(root)
    if as_json:
        title = rm.map.get("title")
        out(json.dumps({"format": 1, "title": title if isinstance(title, str) else None, "items": len(rm.items),
                          "families": len(rm.families), "cards": len(rm.cards), "pages": pages,
                          "findings": as_data(found)}, ensure_ascii=True, allow_nan=False))
        return 1 if found else 0
    out(f"{rm.map.get('title', 'roadmap')}: {len(rm.items)} items in {len(rm.families)} families, {len(rm.cards)} cards",
        "Pages: " + ("not looked at: fix the shape of the data first" if pages is None else
                     f"{pages} generated, each checked against what the renderer draws"),
        f"{len(found)} finding(s):" if found else "No finding.", *(f"- {say(line)}" for line in found))
    return 1 if found else 0


def as_data(found: list) -> list[dict]:
    return [{"code": f.code, "file": f.file, "place": f.place, "params": f.params} for f in found]


# What a closing the range writes is said to be, by the list it is in.
SAID = (("judged", "Judged"), ("elsewhere", "Not judged, since each commit named is another repository's"))
WAY = ("The way out: take the closing out, by hand, in a commit of its own, and close again. A first `close` names a "
       "commit that holds the work. A closing of older work, which names what the base has, comes in a pull request of "
       "its own, with nothing else. When a commit found is one of the base's own, the base given is behind: fetch it.")


def closings(root: Path, span: str, as_json: bool = False) -> int:
    """Each closing the range writes, judged or not and why; then what was found, and the way out."""
    told = ops.closings(root, span)
    if as_json:
        out(json.dumps({"format": 1, **{key: getattr(told, key) for key, _ in SAID}, "findings": as_data(told.found)},
                       ensure_ascii=True, allow_nan=False))
        return 1 if told.found else 0
    lines = [f"{words}: {', '.join(getattr(told, key))}." for key, words in SAID if getattr(told, key)]
    out(*(lines or ["The range writes no closing."]), *([f"{len(told.found)} finding(s):"] if told.found else
        ["No finding."]), *(f"- {say(line)}" for line in told.found), *([WAY] if told.found else []))
    return 1 if told.found else 0


def refused(why: ops.Refused) -> str:
    """A refusal as a person reads it: its sentence, then the findings that are why, each on a line of its own."""
    if why.inline:
        return " ".join([str(why), *map(say, why.found)])
    return "\n".join([str(why), *(f"- {say(line)}" for line in why.found)])


def watched(root: Path) -> tuple[str, ...]:
    """The folders of the data `watch` looks in: none while `notch.toml` has a finding, as no folder is read then."""
    given, found = settings(root)
    return () if found else (given.layout.roadmap, given.layout.cards, given.layout.state)


def stamp(root: Path) -> dict[str, int]:
    """When the `notch.toml` and each TOML file of the roadmap, of the cards and of the state was last written: what
    `watch` compares. A name that starts with a dot is no data, as everywhere the folders are read. A folder that cannot
    be listed, or leaves the project's root, counts as empty, and a link whose target cannot be reached, or leaves the
    root, by the link itself: `check` says what each is."""
    seen = {}
    for rel in [SETTINGS, *(f"{folder}/{name}" for folder in watched(root) for name in tomls(root, folder))]:
        if (written := mtime(root, rel)) is not None:
            seen[rel] = written
    return seen


def tomls(root: Path, folder: str) -> list[str]:
    """The names of the TOML files of a folder of the data; none when it cannot be listed, or leaves the root."""
    where = resolved(root, folder)[0]
    if where is None:
        return []
    try:
        with os.scandir(where) as entries:
            return [entry.name for entry in entries if entry.name.endswith(".toml") and not entry.name.startswith(".")]
    except OSError:
        return []


def mtime(root: Path, rel: str) -> int | None:
    """When a file of the data was written, where it resolves inside the root; else when its link was."""
    where = resolved(root, rel)[0]
    for path, follow in ((where, True), (root / rel, False)):
        try:
            if path is not None:
                return os.stat(path, follow_symlinks=follow).st_mtime_ns
        except OSError:
            continue
    return None


def headed(why: str) -> None:
    out(f"\n[{datetime.datetime.now():%H:%M:%S}] {why}")


def settled(root: Path, again: bool = False) -> bool:
    """Writes the pages, says how it went and what `check` finds; false when another write holds the lock, which leaves
    this one owed. Tried again, a write that finds the lock held once more says nothing, for however long."""
    held = False
    try:
        said = f"{ops.render(root)} pages written"
    except Busy as why:
        if again:
            return False
        said, held = f"{refused(why)}\n`watch` tries again by itself once the lock is free", True
    except ops.Refused as why:
        said = refused(why)
    if again:
        headed("the lock is free")
    out(said)
    check(root)
    return not held


def watch(root: Path, rounds: int | None) -> int:
    """The pages follow the data as it is saved: whenever a TOML file of the roadmap, of the cards or of the state
    changes, is added or is removed, the pages are written again and `check` says what it finds. It looks twice a
    second. A write refused because another holds the lock is owed: with no change of the data, it is tried again at
    each look that finds no lock. The lock is not one of the things compared, or two `watch` would each take the other's
    for a change. A lock that cannot be made leaves nothing owed: on a full disk it may be made again before a page can,
    and the write would stop `watch`."""
    seen: dict[str, int] | None = None
    owed = False
    folders = watched(root)
    what = f"{folders[0]}/*.toml, {folders[1]}/*.toml and {folders[2]}/*.toml" if folders else SETTINGS
    out(f"watching {what}; Ctrl+C to stop")
    try:
        while (rounds is None or rounds > 0) and not GONE:
            now = stamp(root)
            if now != seen:
                seen = now
                headed("the data changed")
                owed = not settled(root)
            elif owed and not stands(root):
                owed = not settled(root, again=True)
            time.sleep(0.5)
            rounds = None if rounds is None else rounds - 1
    except KeyboardInterrupt:
        pass
    return 0


def run(args) -> int:
    root = args.root
    if args.command == "check":
        return check(root, args.json)
    if args.command == "watch":
        return watch(root, args.rounds)
    if args.command == "closings":
        return closings(root, args.range, args.json)
    if args.command == "status":
        out(*ops.status(root))
    elif args.command == "marks":
        out(*ops.marks(root))
    elif args.command == "render":
        out(f"{ops.render(root)} pages written")
    elif args.command == "step":
        proof = ops.step(root, args.id, args.n, args.by, args.on, args.found_ready, args.again)
        out(f"{args.id}: step {args.n} ticked, with the proof {', '.join(proof)}")
    elif args.command == "close":
        ops.close(root, args.id, args.by, args.on, args.commit or [], args.again, args.no_card)
        out(f"{args.id}: the closing is written in {settings(root)[0].layout.state}/{args.id}.toml")
    return 0


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="aidd-notch", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--root", type=Path, default=Path.cwd(), help="the project's folder (default: the current one)")
    sub = ap.add_subparsers(dest="command", required=True)
    sub.add_parser("check").add_argument("--json", action="store_true", help="the findings as data, in ASCII")
    for name in ("status", "render", "marks"):
        sub.add_parser(name)
    sub.add_parser("watch").add_argument("--rounds", type=int, help="stop after this many looks at the files")
    span = sub.add_parser("closings")
    span.add_argument("range", metavar="A..B", help="B is the head of the work, and A the branch it is to enter")
    span.add_argument("--json", action="store_true", help="what is said and found as data, in ASCII")
    one = sub.add_parser("step")
    one.add_argument("id")
    one.add_argument("n", type=int)
    one.add_argument("--found-ready", action="store_true")
    one.add_argument("--by", required=True)
    shut = sub.add_parser("close")
    shut.add_argument("id")
    shut.add_argument("--commit", action="append")
    shut.add_argument("--no-card", action="store_true", help="close an item that has no card")
    shut.add_argument("--by", help="who closes; not with --again, which keeps who closed")
    for parser in (one, shut):
        parser.add_argument("--on", help="the date, today by default")
        parser.add_argument("--again", action="store_true", help="write the record again, after an edit")
    # What the terminal cannot show is written escaped rather than failing the command: a locale of ASCII only.
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(errors="backslashreplace")
    args = ap.parse_args(argv)
    try:
        return run(args)
    except ops.Refused as why:
        print(refused(why), file=sys.stderr)
        return 2


def guarded(command, *args) -> int:
    """A command as a program runs it, the launcher's too. A stream closed before the start (`>&-`, `2>&-`) is
    /dev/null, so that what is stderr's never falls into stdout. A failure no one foresaw exits 3: a write may have been
    left half done, and `check` says what stands; its traceback goes to stderr. Ctrl+C and argparse's exit pass as they
    always did."""
    for name in ("stdout", "stderr"):
        if getattr(sys, name) is None:
            setattr(sys, name, open(os.devnull, "w", encoding="utf-8"))
    try:
        return command(*args)
    except Exception:
        traceback.print_exc()
        print("aidd-notch: an unexpected failure stopped the command; a write may be half done: run `check`",
              file=sys.stderr)
        return 3


def entry(argv: list[str] | None = None) -> int:
    """The command line as the package's script, `python -m aidd_notch` and `python -m aidd_notch.cli` run it."""
    return guarded(main, argv)


if __name__ == "__main__":
    sys.exit(entry())
