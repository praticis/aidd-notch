"""Where the pages and the state are written, what must not stand in a write's way, and which files `render` deletes.
A write goes only through folders, never through a symbolic link, counted from the root in (the root, and what is
above it, may be links: on macOS `/tmp` is one), and writes each file first at its `.partial`, which must be nothing
or a plain file. `check` says what stands in the way, in the words every write refuses with, before it writes
anything: with `check` clear, no write refuses for it. A link that appears during a write is past this guard: the
write does not follow one at its `.partial`, and a folder swapped for a link is best effort, as the README says."""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from aidd_notch.findings import Finding
from aidd_notch.store import Roadmap

# The folders of the pages `render` lists and deletes in, and the form of a page in each. A page of a card or of a
# family that left has that form too, and goes, as does a `.partial` a write left; in any case of letters, as on a disk
# that does not tell `Base.md` from `base.md` the page written after would keep the leftover's name.
FORMS = {"": r"(ROADMAP|STANDING)\.md", "roadmap": r"[a-z0-9][a-z0-9_.-]*\.md",
         "cards": r"[A-Z]{1,2}[0-9]+(\.[0-9]+)*\.md"}


def standing(path: Path) -> str | None:
    """What stands at a path, its link not followed: none, `link`, `folder` or `file`. Under a file, or a folder that
    cannot be listed, nothing is seen: what stands there is said in its own words."""
    try:
        mode = path.lstat().st_mode
    except OSError:
        return None
    return "link" if stat.S_ISLNK(mode) else "folder" if stat.S_ISDIR(mode) else "file"


def way(root: Path, rel: str, folder: bool) -> Finding | None:
    """The first thing in the way of a path, its parts from the root in; none when nothing is."""
    parts = rel.split("/")
    for k in range(1, len(parts) + 1):
        at = "/".join(parts[:k])
        now, last = standing(root / at), k == len(parts)
        if now is None:
            return None
        if now == "link":
            return Finding("path-link", at)
        if now == "file" and (folder or not last):
            return Finding("path-not-folder", at)
        if now == "folder" and last and not folder:
            return Finding("path-folder", at)
    return None


def in_the_way(rm: Roadmap, pages: list[str]) -> list[Finding]:
    """What stands in the way of a write of the pages or of a state: in the folders `render` lists, at each page, at
    the state of each card, with a state or not yet, and at the `.partial` of each."""
    found: dict[str, Finding] = {}
    layout = rm.layout
    folders = [layout.pages, *(f"{layout.pages}/{name}" for name in FORMS if name), layout.state]
    files = [*pages, *(f"{layout.state}/{name}.toml" for name in rm.cards)]
    for rel, folder in [*((rel, True) for rel in folders), *((rel, False) for rel in files)]:
        if (why := way(rm.root, rel, folder)) and why.file not in found:
            found[why.file] = why
        if not folder and standing(rm.root / f"{rel}.partial") in ("link", "folder"):
            found.setdefault(f"{rel}.partial", Finding("partial-in-the-way", f"{rel}.partial"))
    return list(found.values())


def leftovers(rm: Roadmap, pages: list[str]) -> tuple[list[Path], list[Finding]]:
    """The files `render` deletes: in each folder of the pages, one of a page's form, or its `.partial`, that the data
    does not generate now; and each folder it cannot list, but for a file in its place, which `in_the_way` says once. A
    name that starts with a dot is never a page."""
    gone, unlisted, root = [], [], rm.root
    for name, form in FORMS.items():
        folder = root / rm.layout.pages / name if name else root / rm.layout.pages
        try:
            with os.scandir(folder) as entries:
                listed = [entry for entry in entries if not entry.name.startswith(".") and entry.is_file()]
        except (FileNotFoundError, NotADirectoryError):
            continue
        except OSError as why:
            unlisted.append(Finding("pages-folder-unreadable", folder.relative_to(root).as_posix(),
                                    params={"detail": why.strerror or str(why)}))
            continue
        gone += [Path(entry.path) for entry in listed if re.fullmatch(f"{form}(\\.partial)?", entry.name, re.IGNORECASE)
                 and Path(entry.path).relative_to(root).as_posix() not in pages]
    return sorted(gone), unlisted
