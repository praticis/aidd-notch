"""What the tool asks of git, and only asks: whether each closing commit given exists in its repository. Until a project
says where its repositories are, the one within reach is the git that holds the project's root, and only for a card of
one repository. `check` never runs git: CI's clone is shallow, and the example's commits are made up."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path

from aidd_notch.findings import Finding

# What would send `git -C` to another repository than the root's, as inside a hook.
ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES")


def git(root: Path, *args: str, given: str = "") -> subprocess.CompletedProcess | None:
    """Git run on the root, or none when it cannot run: not installed, or past its time."""
    env = {key: value for key, value in os.environ.items() if key not in ELSEWHERE}
    try:
        # Its complaints are in the system's encoding, which Python may not take for its own: no one reads them.
        return subprocess.run(["git", "-C", str(root), *args], input=given, stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, encoding="utf-8", timeout=10, env=env)
    except (OSError, subprocess.TimeoutExpired):
        return None


def unfound(root: Path, names: list[str], commits: list[str]) -> list[Finding]:
    """Why each commit given cannot be taken as found; nothing when each is a commit of the root's git. A repository
    that cannot be reached is a reason of its own, never a pass."""
    if not commits:
        return []
    if len(names) != 1:
        return [Finding("commit-many-repositories", params={"commit": commit}) for commit in commits]
    done = git(root, "cat-file", "--batch-check=%(objectname) %(objecttype)",
               given="".join(f"{commit.split('@', 1)[-1]}\n" for commit in commits))
    answers = done.stdout.splitlines() if done is not None and done.returncode == 0 else []
    if len(answers) != len(commits):
        return [Finding("commit-no-git", params={"commit": commit, "root": str(root)}) for commit in commits]
    return [why for commit, answer in zip(commits, answers) if (why := judged(root, commit, answer))]


def judged(root: Path, commit: str, answer: str) -> Finding | None:
    """One line of `cat-file --batch-check`: `<sha> commit` passes; any other answer is why it does not."""
    kind = answer.rsplit(" ", 1)[-1]
    if kind == "commit":
        return None
    if kind == "ambiguous":
        return Finding("commit-ambiguous", params={"commit": commit})
    if kind != "missing":
        return Finding("commit-not-commit", params={"commit": commit, "object": kind})
    shallow = git(root, "rev-parse", "--is-shallow-repository")
    if shallow is None or shallow.stdout.strip() != "false":
        return Finding("commit-shallow", params={"commit": commit})
    return Finding("commit-missing", params={"commit": commit})
