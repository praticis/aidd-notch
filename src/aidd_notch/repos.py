"""What the tool asks of git, and only asks: whether it ignores a proof, whether each commit of a closing exists in its
repository, and whether it holds the proofs, by the git of the folder `notch.toml` gives it; with none declared, by the
one that holds the project's root. `check` never runs git: CI's clone is shallow, and the example's commits are made up."""
from __future__ import annotations

import os
import subprocess
from pathlib import Path, PurePosixPath

from aidd_notch.findings import Finding
from aidd_notch.reach import split
from aidd_notch.state import owners

# What would send `git -C` to another repository than its folder's, as inside a hook.
ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
             "GIT_INDEX_FILE")

# What a commit has at a path that is no file: a folder, or a link to what the commit does not hold in its folder.
OTHER = object()
# What `cat-file --follow-symlinks` says of a link it does not follow to a file, before the length of its answer.
FOLLOWED = (b"symlink", b"dangling", b"loop", b"notdir")


def git(where: Path, *args: str, given: str = "") -> subprocess.CompletedProcess | None:
    """Git run on a folder, its answer in bytes, or none when it cannot run: not installed, past its time, or given a
    name that the system does not take, as one the locale's encoding cannot write."""
    # A commit is what its hash names, not what this clone alone puts in its place.
    env = {key: value for key, value in os.environ.items() if key not in ELSEWHERE} | {"GIT_NO_REPLACE_OBJECTS": "1"}
    # A path of a commit is in UTF-8 whatever the system's encoding, which may not have its letters.
    words = [arg.encode("utf-8", "surrogateescape") for arg in args]
    try:
        # Its complaints are in the system's encoding, which Python may not take for its own: no one reads them.
        return subprocess.run(["git", "-C", str(where), *words], input=given.encode("utf-8"), stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=10, env=env)
    except (OSError, UnicodeError, subprocess.TimeoutExpired):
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
    # Git takes a branch or a tag of that name before the commit: it moves, and what a closing names does not.
    if kind == "ambiguous" or not answer.startswith(commit.split("@", 1)[1]):
        return Finding("commit-ambiguous", params={"commit": commit})
    if kind == "commit":
        return None
    if kind != "missing":
        return Finding("commit-not-commit", params={"commit": commit, "object": kind})
    if said(git(where, "rev-parse", "--is-shallow-repository")).strip() != "false":
        return Finding("commit-shallow", params={"commit": commit})
    return Finding("commit-missing", params={"commit": commit})


def ignored(root: Path, place: str, path: str) -> bool:
    """Whether git ignores a file, which a commit of its repository would then lack: one it holds already is not ignored.
    With no answer, as with no git, the file is not said ignored: a closing looks for it in the commit."""
    where = root / place
    if foreign(where, place):
        return False
    # The program that a repository's settings may name to watch its files is never run.
    done = git(where, "-c", "core.fsmonitor=false", "check-ignore", "-q", "--", f"./{PurePosixPath(path)}")
    return done is not None and done.returncode == 0


def lacking(root: Path, places: dict[str, str], first: str | None, steps: dict[int, dict],
            commits: list[str]) -> list[Finding]:
    """What the commits of a closing lack of the proofs of the steps given, by number, each proof read in the commit of
    its repository; `first` is the name of the root's. A commit git does not give whole says nothing of a proof."""
    of = dict(zip(owners(commits), commits))
    whose = {proof: of.get(split(proof)[0] or first, commits[0]) for step in steps.values() for proof in step["proof"]}
    texts: dict[str, str | None] = {}
    for repo, commit in of.items():
        proofs = [proof for proof in whose if whose[proof] == commit]
        held = blobs(root / places.get(repo, "."), commit, [split(proof)[1] for proof in proofs]) if proofs else []
        if held is None:
            return [Finding("commit-unread", params={"commit": commit})]
        texts.update(zip(proofs, held))
    return [why for n, step in steps.items() for why in unheld(n, step, texts, whose)]


def unheld(n: int, step: dict, texts: dict[str, str | None], whose: dict[str, str]) -> list[Finding]:
    """Each proof of a step that its commit does not hold, and each term that none of them holds there."""
    found = [Finding("commit-without-proof", params={"commit": whose[proof], "path": proof, "step": str(n)})
             for proof in step["proof"] if texts[proof] is None]
    held = "\n".join(texts[proof] or "" for proof in step["proof"])
    commits = ", ".join(dict.fromkeys(whose[proof] for proof in step["proof"]))
    return found + [Finding("commit-without-term", params={"commit": commits, "step": str(n), "term": term})
                    for term in step.get("proof_has", []) if term not in held]


def blobs(where: Path, commit: str, paths: list[str]) -> list[str | None] | None:
    """The text of each file as a commit holds it, its links followed inside the folder alone; none for one it does not
    hold, and none at all when git does not give what the commit lists. It is asked of the folder's own tree: the root
    may be below the top of its git, and a link that leaves the folder is no file of it."""
    name, files = commit.split("@", 1)[1], [str(PurePosixPath(path)) for path in paths]
    texts: list | None = [None] * len(files)
    if tree := said(git(where, "rev-parse", "--quiet", "--verify", f"{name}:./")).strip():
        done = git(where, "cat-file", "--batch", "--follow-symlinks", given="".join(f"{tree}:{file}\n" for file in files))
        texts = answered(done.stdout, len(files)) if done is not None and done.returncode == 0 else None
    if texts is None:
        return None
    gone = [file for file, text in zip(files, texts) if text is None]
    return None if gone and lost(where, name, gone) else [None if text is OTHER else text for text in texts]


def lost(where: Path, name: str, files: list[str]) -> bool:
    """Whether what git calls missing may be missing only here, as in a partial clone: the commit lists the file, or a
    link on the way to it, since git says otherwise that a link leads to what the commit does not hold."""
    ways = {str(way) for file in files for way in (PurePosixPath(file), *PurePosixPath(file).parents)} - {"."}
    done = git(where, "ls-tree", "-z", name, "--", *(f"./{way}" for way in sorted(ways)))
    if done is None or done.returncode:
        return True
    # Asked for a folder and for a file in it, git lists the folder's other files too.
    held = (line.partition("\t") for line in done.stdout.decode("utf-8", "surrogateescape").split("\0") if line)
    return any(way in ways and what.split(" ")[1] == "blob" for what, _, way in held)


def answered(out: bytes, count: int) -> list | None:
    """The answers of `cat-file --batch`: a text, none for what is missing, `OTHER` for what is there and is no file; none
    at all when they are not so many."""
    texts: list = []
    for _ in range(count):
        head, _, out = out.partition(b"\n")
        words = head.split(b" ")
        if words[-1] == b"missing":
            texts.append(None)
        elif words[-1].isdigit() and (words[0] in FOLLOWED or len(words) == 3):
            size = int(words[-1])
            texts.append(out[:size].decode("utf-8", "replace") if words[1] == b"blob" else OTHER)
            out = out[size + 1:]
        else:
            return None
    return texts
