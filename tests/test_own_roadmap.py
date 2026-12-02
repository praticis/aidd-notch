"""This project's own roadmap: no file of it names the private working folder, and no path in it leaves the root.

That folder is git-ignored and may be deleted at any time, so nothing public may point into it or quote it."""
import re
import shutil
import tomllib
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
PLACES = ("roadmap", "cards", "pages", "state")
PRIVATE = re.compile(r"\.local\b", re.IGNORECASE)


def strings(value, key=""):
    """Each text of a TOML value, with the key that holds it."""
    if isinstance(value, str):
        yield key, value
    elif isinstance(value, list):
        for one in value:
            yield from strings(one, key)
    elif isinstance(value, dict):
        for name, one in value.items():
            yield from strings(one, name)


def outside(root: Path, path: str) -> bool:
    # Resolved, so that a symlink or a case the disk ignores cannot reach the folder by another spelling.
    full = (root / path).resolve()
    return not full.is_relative_to(root) or bool(PRIVATE.search(full.relative_to(root).as_posix()))


def leaks(root: Path) -> list[str]:
    """Where the roadmap names the private folder, in its raw text or in a value, or a path of it leaves the root."""
    root = root.resolve()
    files = [f for place in PLACES for f in sorted((root / place).rglob("*")) if f.is_file()]
    files += [f for f in [root / "notch"] if f.is_file()]
    found = []
    for file in files:
        at = file.relative_to(root).as_posix()
        text = file.read_text(encoding="utf-8", errors="replace")
        # The raw text holds a comment, and only the values hold what an escape such as `.` spells.
        values = list(strings(tomllib.loads(text))) if file.suffix == ".toml" else []
        if PRIVATE.search(text) or any(PRIVATE.search(value) for _, value in values):
            found.append(f"{at}: names the private folder")
        found += [f"{at}: {value} leaves the root" for key, value in values
                  if key in ("proof", "path") and outside(root, value)]
    return found


def step(path: str) -> str:
    return f'\n[[step]]\ndo = "Planted."\nproof = ["{path}"]\n'


PLANTED = {
    "a comment": ("roadmap/map.toml", "\n# the notes are in .local/plans\n"),
    "a value with an escape": ("roadmap/map.toml", '\nnote = "kept in \\u002elocal"\n'),
    "a proof in another case": ("cards/N4.toml", step(".Local/x.md")),
    "a proof that climbs out": ("cards/N4.toml", step("../outside.md")),
    "an absolute proof": ("cards/N4.toml", step("/etc/hosts")),
    "a read path that climbs out": ("cards/N4.toml", '\n[[read]]\npath = "../x.md"\nmark = "00000000"\n'),
    "a stray file in the pages": ("pages/notes.txt", "see .local/x\n"),
    "a state file": ("state/N1.toml", 'by = ".local"\n'),
    "the launcher": ("notch", "# reads .local/roadmap\n"),
}


def plant(tmp_path: Path, rel: str, text: str) -> Path:
    root = tmp_path / "copy"
    for place in ("roadmap", "cards", "pages"):
        shutil.copytree(ROOT / place, root / place)
    file = root / rel
    file.parent.mkdir(parents=True, exist_ok=True)
    with file.open("a", encoding="utf-8", newline="\n") as out:
        out.write(text)
    return root


def test_the_roadmap_names_no_private_folder_and_keeps_its_paths_in():
    assert leaks(ROOT) == []


@pytest.mark.parametrize(("rel", "text"), PLANTED.values(), ids=PLANTED.keys())
def test_a_planted_leak_is_found(tmp_path, rel, text):
    found = leaks(plant(tmp_path, rel, text))
    assert found and all(f.startswith(f"{rel}: ") for f in found), found
