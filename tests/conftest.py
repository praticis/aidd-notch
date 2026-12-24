"""What the tests share: a copy of the example project for each case, so the example itself is never touched, and the
command line run on it."""
import os
import shlex
import shutil
import subprocess
import sys
import tomllib
from pathlib import Path

import pytest

from aidd_notch import cli

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "shelf"
# Git with no global or system configuration and a fixed author, so a test passes on a machine with no identity and
# never asks to sign a commit.
WHO = {"NAME": "A tester", "EMAIL": "tester@example.com"}
ENV = {**os.environ, "GIT_CONFIG_GLOBAL": os.devnull, "GIT_CONFIG_NOSYSTEM": "1",
       **{f"GIT_{role}_{key}": value for role in ("AUTHOR", "COMMITTER") for key, value in WHO.items()}}


@pytest.fixture
def project(tmp_path):
    return shutil.copytree(EXAMPLE, tmp_path / "shelf")


@pytest.fixture
def repo(tmp_path):
    """A copy of the example in a git repository of its own, with this checkout's launcher."""
    root = proven(shutil.copytree(EXAMPLE, tmp_path / "shelf"))
    shutil.copy(EXAMPLE.parents[1] / "notch", root / "notch")
    git(root, "init", "-q", "-b", "main")
    # A user's attribute that has git take the TOML for binary, which hides it from `git log -G`: the launcher must
    # read the history under it.
    (root / ".git" / "info").mkdir(exist_ok=True)
    (root / ".git" / "info" / "attributes").write_text("*.toml -diff\n", encoding="utf-8")
    git(root, "add", "-A")
    git(root, "commit", "-q", "-m", "start")
    return root


# A user's settings that change what git shows: a merge's diff in `git log -m`, the files `git status` lists, and
# pathspecs read as paths. The launcher must read the same history, and see the same tree, under them.
LAUNCHED = {**ENV, "GIT_CONFIG_COUNT": "2", "GIT_CONFIG_KEY_0": "log.diffMerges", "GIT_CONFIG_VALUE_0": "remerge",
            "GIT_CONFIG_KEY_1": "status.showUntrackedFiles", "GIT_CONFIG_VALUE_1": "no", "GIT_LITERAL_PATHSPECS": "1"}


def notch(root, *args):
    return subprocess.run([sys.executable, str(root / "notch"), *args], env=LAUNCHED, capture_output=True, text=True)


def run(root, capsys, *args):
    code = cli.main(["--root", str(root), *args])
    return code, capsys.readouterr().out


def swap(root, rel, old, new):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, (rel, old)
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")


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
            for p in sorted((root / folder).glob("*")) if p.is_file()}


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], env=ENV, check=True, capture_output=True, text=True).stdout


def folder(root, key):
    """A folder of the project, as its `notch.toml` gives it, or today's."""
    settings = root / "notch.toml"
    given = tomllib.loads(settings.read_text(encoding="utf-8")).get("paths", {}) if settings.is_file() else {}
    return given.get(key, key)


def prove(root, name, *steps):
    """Writes in the copy what each given step of a card asks of its proof, as its work would: each file, and each term
    added to the first one. The example leaves these steps undone, and a tick without its proof is refused."""
    card = tomllib.loads((root / folder(root, "cards") / f"{name}.toml").read_text(encoding="utf-8"))
    for n in steps:
        step = card["step"][n - 1]
        for i, rel in enumerate(step["proof"]):
            path = root / rel
            path.parent.mkdir(parents=True, exist_ok=True)
            text = path.read_text(encoding="utf-8") if path.is_file() else ""
            terms = "" if i else "".join(f"{term}\n" for term in step.get("proof_has", []))
            path.write_text(text + terms, encoding="utf-8", newline="\n")
    return root


def proven(root):
    """The copy with every step it leaves undone proven: the steps the tests tick."""
    prove(root, "B2", 3, 4)
    return prove(root, "B3", 1, 2, 3)


@pytest.fixture
def known(monkeypatch):
    """Every commit of a closing taken as found, with the proofs in it: the copy has no git, and what a test asks is not
    git's answer."""
    from aidd_notch import repos
    monkeypatch.setattr(repos, "unfound", lambda root, places, commits: [])
    monkeypatch.setattr(repos, "lacking", lambda root, places, first, steps, commits: [])


def as_json(root, capsys, *env):
    """`check --json` on the root: in this process, or, with an environment, in one of its own."""
    if not env:
        code = cli.main(["--root", str(root), "check", "--json"])
        said = capsys.readouterr()
        return code, said.out.encode(), said.err
    done = subprocess.run([sys.executable, "-m", "aidd_notch", "--root", str(root), "check", "--json"],
                          env={**os.environ, **env[0]}, capture_output=True)
    return done.returncode, done.stdout, done.stderr.decode()


ASCII = {"LC_ALL": "C", "LANG": "C", "PYTHONUTF8": "0", "PYTHONCOERCECLOCALE": "0"}


def said_in(root, env, *args):
    """A command in a process of its own, with the given environment and no encoding forced on its streams."""
    mine = {key: value for key, value in os.environ.items() if key not in ("PYTHONIOENCODING", "LC_CTYPE")}
    done = subprocess.run([sys.executable, "-m", "aidd_notch", "--root", str(root), *args], env={**mine, **env},
                          capture_output=True)
    return done.returncode, done.stdout, done.stderr


# A module Python loads at start, from the PYTHONPATH a test gives: it has the function `BOOM` names raise `BOOM_WITH`.
BOOM = """import importlib, os
if os.environ.get("BOOM"):
    module, name = os.environ["BOOM"].rsplit(".", 1)
    def boom(*args, **kwargs):
        raise {"KeyboardInterrupt": KeyboardInterrupt}.get(os.environ.get("BOOM_WITH"), RuntimeError)("an injected failure")
    setattr(importlib.import_module(f"aidd_notch.{module}"), name, boom)
"""


def script(root, tmp_path, *args, boom="", boom_with="", shell=""):
    """The package's script on the root, in a process of its own, with a failure injected and the shell's redirections."""
    (tmp_path / "boot").mkdir(exist_ok=True)
    (tmp_path / "boot" / "sitecustomize.py").write_text(BOOM, encoding="utf-8")
    env = {**os.environ, "PYTHONPATH": str(tmp_path / "boot"), "BOOM": boom, "BOOM_WITH": boom_with}
    command = " ".join(shlex.quote(part) for part in [shutil.which("aidd-notch"), "--root", str(root), *args])
    return subprocess.run(["sh", "-c", f"{command} {shell}"], env=env, capture_output=True, text=True)
