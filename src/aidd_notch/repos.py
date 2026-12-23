"""What the tool asks of git, and only asks: whether each closing commit given exists in its repository, by the git of the
folder `notch.toml` gives it; with none declared, by the one that holds the project's root. `check` never runs git: CI's
clone is shallow, and the example's commits are made up."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from aidd_notch.findings import Finding

# What would send `git -C` to another repository than its folder's, as inside a hook.
ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")


def git(where: Path, *args: str, given: str = "") -> subprocess.CompletedProcess | None:
    """Git run on a folder, its answer in bytes, or none when it cannot run: not installed, or past its time."""
    env = {key: value for key, value in os.environ.items() if key not in ELSEWHERE}
    try:
        # Its complaints are in the system's encoding, which Python may not take for its own: no one reads them.
        return subprocess.run(["git", "-C", str(where), *args], input=given.encode("utf-8"), stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=10, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None


def said(done: subprocess.CompletedProcess | None) -> str:
    """What git answered, as text; nothing when it did not run, or failed."""
    return done.stdout.decode("utf-8", "replace") if done is not None and done.returncode == 0 else ""


def unfound(root: Path, places: dict[str, str], commits: list[str]) -> list[Finding]:
    """Why each commit cannot be taken as found; nothing when each is a commit of its own repository's git, by the place
    `notch.toml` gives it. A repository that cannot be reached is a reason of its own, never a pass."""
    return [why for commit in commits if (why := one(root, places.get(commit.split("@", 1)[0], "."), commit))]


def foreign(where: Path, place: str) -> bool:
    """Whether the git that answers in a declared repository's folder is another's, as the one around a submodule not
    fetched: an empty line and `true` say that the folder is the top of a work tree of its own. The root's git is the
    one the root is in, wherever its top is."""
    return place != "." and said(git(where, "rev-parse", "--show-cdup", "--is-inside-work-tree")) != "\ntrue\n"


def one(root: Path, place: str, commit: str) -> Finding | None:
    where, name = root / place, commit.split("@", 1)[1]
    answers = [] if foreign(where, place) else said(
        git(where, "cat-file", "--batch-check=%(objectname) %(objecttype)", given=f"{name}\n")).splitlines()
    if len(answers) != 1:
        return Finding("commit-no-git", params={"commit": commit, "path": str(where)})
    return judged(where, commit, answers[0])


def judged(where: Path, commit: str, answer: str) -> Finding | None:
    """One line of `cat-file --batch-check`: `<sha> commit` passes; any other answer is why it does not."""
    kind = answer.rsplit(" ", 1)[-1]
    if kind == "commit" and answer.startswith(commit.split("@", 1)[1]):
        return None
    # Git takes a branch or a tag of that name before the commit: it moves, and what a closing names does not.
    if kind in ("commit", "ambiguous"):
        return Finding("commit-ambiguous", params={"commit": commit})
    if kind != "missing":
        return Finding("commit-not-commit", params={"commit": commit, "object": kind})
    if said(git(where, "rev-parse", "--is-shallow-repository")).strip() != "false":
        return Finding("commit-shallow", params={"commit": commit})
    return Finding("commit-missing", params={"commit": commit})
