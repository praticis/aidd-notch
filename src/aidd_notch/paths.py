"""Where the pages and the state are written, what must not stand in a write's way, and which files `render` deletes.
A write goes only through folders, never through a symbolic link, counted from the root in (the root, and what is
above it, may be links: on macOS `/tmp` is one), and writes each file first at its `.partial`, which must be nothing
or a plain file. `check` says what stands in the way, in the words every write refuses with, before it writes
anything: with `check` clear, no write refuses for it. A link that appears during a write is past this guard: the
write does not follow one at its `.partial`, and a folder swapped for a link is best effort, as
`docs/pages-folder.md` says."""
from __future__ import annotations

import os
import re
import stat
from pathlib import Path

from aidd_notch.findings import Finding
from aidd_notch.inside import GITS, OUTSIDE
from aidd_notch.model import FORMS as TEXTS
from aidd_notch.store import Roadmap, resolved

# The folders of the pages `render` lists and deletes in, and the form of a page in each. A page of a card or of a
# family that left has that form too, and goes, as does a `.partial` a write left; in any case of letters, as on a disk
# that does not tell `Base.md` from `base.md` the page written after would keep the leftover's name.
FORMS = {"": r"(ROADMAP|STANDING)\.md", "roadmap": r"[a-z0-9][a-z0-9_.-]*\.md",
         "cards": TEXTS["id"] + r"\.md"}


def page_form(key: str, name: str) -> bool:
    """Whether a name has the form of a page of a folder of the pages, or of its `.partial`."""
    return re.fullmatch(f"{FORMS[key]}(\\.partial)?", name, re.IGNORECASE | re.ASCII) is not None


def goes(root: Path, pages: str, rel: str) -> bool:
    """Whether `render` deletes a file of the pages' folder that the data does not generate: one of a page's form right
    in a folder it lists, that folder found as the disk finds it, which may not tell `Cards` from `cards`."""
    path = root / rel
    for key in FORMS:
        if page_form(key, path.name) and same(path.parent, root / pages / key):
            return True
    return False


def regular(root: Path, rels: list[str]) -> tuple[list[str], list[Finding]]:
    """Of entries of the pages' folder, by their path from the root, those that are regular files, their link followed,
    and a finding in the place of each that cannot be told one or not, one that resolves outside the root included,
    never read: what `check` and `render` both go by. A link to nothing is no file, and nothing to say."""
    files, untold = [], []
    for rel in rels:
        if (why := resolved(root, rel)[1]) in (OUTSIDE, GITS):
            untold.append(Finding("pages-entry-unreadable", rel, params={"detail": why}))
            continue
        try:
            if stat.S_ISREG((root / rel).stat().st_mode):
                files.append(rel)
        except FileNotFoundError:
            continue
        except OSError as why:
            untold.append(Finding("pages-entry-unreadable", rel, params={"detail": why.strerror or str(why)}))
    return files, untold


def contents(root: Path, rel: str) -> tuple[list[os.DirEntry], str | None]:
    """The entries of a folder of the pages, by name, but a dot's, listed where the folder was checked to resolve; or
    why its listing fails. One that does not exist, or a file in its place, holds nothing, nor does one that leaves the
    root, which `in_the_way` says."""
    where, why = resolved(root, rel)
    if where is None:
        return [], None if why in (OUTSIDE, GITS) else why
    try:
        with os.scandir(where) as listing:
            return sorted((entry for entry in listing if not entry.name.startswith(".")), key=lambda e: e.name), None
    except (FileNotFoundError, NotADirectoryError):
        return [], None
    except OSError as error:
        return [], error.strerror or str(error)


def same(a: Path, b: Path) -> bool:
    try:
        return os.path.samefile(a, b)
    except OSError:
        return False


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
    the state of each item and of each card, with a state or not yet, and at the `.partial` of each, but past a link
    already said: what lies there is not the project's to tell."""
    found: dict[str, Finding] = {}
    layout = rm.layout
    folders = [layout.pages, *(f"{layout.pages}/{name}" for name in FORMS if name), layout.state]
    files = [*pages, *(f"{layout.state}/{name}.toml" for name in {**rm.cards, **rm.items})]
    for rel, folder in [*((rel, True) for rel in folders), *((rel, False) for rel in files)]:
        if (why := way(rm.root, rel, folder)) and why.file not in found:
            found[why.file] = why
        partial = f"{rel}.partial"
        if not folder and (why is None or why.file == rel) and standing(rm.root / partial) in ("link", "folder"):
            found.setdefault(partial, Finding("partial-in-the-way", partial))
    return list(found.values())


def unsaid(found: list[Finding], way: list[Finding]) -> list[Finding]:
    """The findings of the pages' folder, but an entry that cannot be told a file at a path, or under one, that what
    stands in a write's way already names: each is said once, in the words of the refusal."""
    named = {finding.file for finding in way}
    return [f for f in found if not (f.code == "pages-entry-unreadable"
                                     and any(f.file == rel or f.file.startswith(f"{rel}/") for rel in named))]


def leftovers(rm: Roadmap, pages: list[str]) -> tuple[list[Path], list[Finding]]:
    """The files `render` deletes: in each folder of the pages, one of a page's form, or its `.partial`, that the data
    does not generate now; and each folder it cannot list, but for a file in its place, which `in_the_way` says once,
    and each entry there that cannot be told a file or not. A name that starts with a dot is never a page."""
    gone, unlisted, root = [], [], rm.root
    for name in FORMS:
        folder = f"{rm.layout.pages}/{name}".rstrip("/")
        seen, why = contents(root, folder)
        unlisted += [Finding("pages-folder-unreadable", folder, params={"detail": why})] if why else []
        files, untold = regular(root, [rel for entry in seen if (rel := f"{folder}/{entry.name}") not in pages])
        gone += [root / rel for rel in files if page_form(name, Path(rel).name)]
        unlisted += untold
    return sorted(gone), unlisted
