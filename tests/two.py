"""What the tests of a project with more than one repository share: the `[[repo]]` of its `notch.toml`, and a card of the
example with the repositories and the steps a case gives, in the place of the open B3's."""
import tomllib

import pytest
from conftest import ask, git, put, written

from aidd_notch import ops
from aidd_notch.marks import mark

API = "def listed():\n"
BESIDE = {"shelf": ".", "lib": "../lib"}


def declare(root, repos, *lines):
    """A `notch.toml` with each repository given, by its name, at its path, after the lines given."""
    put(root, "notch.toml", "".join(f"{line}\n" for line in lines) + "".join(
        f'\n[[repo]]\nname = "{name}"\npath = "{path}"\n' for name, path in repos.items()))


def quoted(texts):
    return "[" + ", ".join(f'"{text}"' for text in texts) + "]"


def carded(root, repos, *steps, name="B3"):
    """The card of an item of the example, written again, open and with no tick: each step is its proofs and its terms."""
    with (root / "roadmap" / "base.toml").open("rb") as file:
        item = next(one for one in tomllib.load(file)["item"] if one["id"] == name)
    lines = [f'item = "{name}"', f'item_mark = "{mark(item)}"', 'executes = "anyone"', f"repos = {quoted(repos)}",
             "ordered = true"]
    for n, (proofs, terms) in enumerate(steps, 1):
        lines += ["", "[[step]]", f'do = "Step {n}."', f"proof = {quoted(proofs)}"]
        lines += [f"proof_has = {quoted(terms)}"] if terms else []
    put(root, f"cards/{name}.toml", "\n".join(lines) + "\n")
    (root / "state" / f"{name}.toml").unlink(missing_ok=True)


def ticked(root, capsys, repos, *steps):
    """The card of B3 with each step given ticked."""
    carded(root, repos, *steps)
    for n in range(1, len(steps) + 1):
        code, out = ask(root, capsys, "step", "B3", str(n), "--by", "agent")
        assert code == 0, out


def close(root, capsys, *commits, name="B3", again=False):
    flags = ["--again"] if again else ["--by", "author"]
    return ask(root, capsys, "close", name, *flags, *(word for commit in commits for word in ("--commit", commit)))


def refused(root, commits, again=False):
    """The codes of a closing refused, each with its commit and what it says is not there; nothing is written."""
    kept = written(root)
    with pytest.raises(ops.Refused) as refusal:
        ops.close(root, "B3", None if again else "author", None, commits, again)
    assert written(root) == kept
    return [(f.code, f.params["commit"], f.params.get("path", f.params.get("term"))) for f in refusal.value.found]


def committed(where, files=None):
    """The files written in a git repository at the folder, begun when there is none, and committed, or all it has when
    none is given; the commit's hash."""
    where.mkdir(parents=True, exist_ok=True)
    if not (where / ".git").exists():
        git(where, "init", "-q", "-b", "main")
    for rel, text in (files or {}).items():
        put(where, rel, text)
    git(where, "add", *(files or ["-A"]))
    git(where, "commit", "-q", "--allow-empty", "-m", "work")
    return git(where, "rev-parse", "HEAD").strip()
