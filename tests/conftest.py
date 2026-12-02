"""What the tests share: a copy of the example project for each case, so the example itself is never touched, and the
command line run on it."""
import shutil
import tomllib
from pathlib import Path

import pytest

from aidd_notch import cli

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "shelf"


@pytest.fixture
def project(tmp_path):
    return shutil.copytree(EXAMPLE, tmp_path / "shelf")


def run(root, capsys, *args):
    code = cli.main(["--root", str(root), *args])
    return code, capsys.readouterr().out


def swap(root, rel, old, new):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, (rel, old)
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


# The example's state, and what the state tests share.

B1_STATE = """[done]
1 = { on = "2026-11-17", by = "agent", mark = "30db07ba" }
2 = { on = "2026-11-17", by = "agent", mark = "b804a81a" }

[closed]
on = "2026-11-18"
by = "author"
item_mark = "92fe2830"
commits = ["shelf@3f9c2ab"]
"""
B2_STATE = """[done]
1 = { on = "2026-11-24", by = "agent", mark = "c7149ee2" }
2 = { on = "2026-11-25", by = "agent", mark = "f8017ece" }
"""
B1_STEP_1 = ('[[step]]\ndo = "Create the `src/` folder and the pipeline that runs the tests on every push."\n'
             'proof = ["ci/pipeline.yml"]\nproof_has = ["pytest"]\n\n')
B2_STEP_1 = ('[[step]]\ndo = "Model the book: title, author, shelf number and whether it is on the shelf."\n'
             'proof = ["src/books/model.py"]\nproof_has = ["class Book"]\n\n')


def ask(root, capsys, *args):
    """The command line on the project: its exit code and all it printed, a refusal included."""
    try:
        code = cli.main(["--root", str(root), *args])
    except SystemExit as stop:
        code = stop.code
    said = capsys.readouterr()
    return code, said.out + said.err


def put(root, rel, text):
    (root / rel).parent.mkdir(parents=True, exist_ok=True)
    (root / rel).write_text(text, encoding="utf-8", newline="\n")


def state(root, name):
    path = root / "state" / f"{name}.toml"
    return tomllib.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def cards(root):
    return {p.name: p.read_bytes() for p in sorted((root / "cards").glob("*.toml"))}


def written(root):
    """Every file of the cards and of the state, as bytes: what a refused command must leave as it found, a file left
    half written included."""
    return {p.relative_to(root).as_posix(): p.read_bytes() for folder in ("cards", "state")
            for p in sorted((root / folder).glob("*"))}
