"""What the tool asks of git, and only asks, but in the folder apart that `aside` makes: whether it ignores a proof,
whether each commit of a closing exists in its repository, and whether it holds the proofs, by the git of the folder
`notch.toml` gives it; with none declared, by the one that holds the project's root; and, apart, what a range adds.
`check` never runs git: CI's clone is shallow, and the example's commits are made up."""
from __future__ import annotations

import os
import subprocess
from collections.abc import Iterable
from pathlib import Path, PurePosixPath

from aidd_notch.findings import Finding
from aidd_notch.reach import split
from aidd_notch.state import owners

# What would send `git -C` to another repository than its folder's, as inside a hook, or change how it takes a path.
ELSEWHERE = ("GIT_DIR", "GIT_WORK_TREE", "GIT_COMMON_DIR", "GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES",
             "GIT_INDEX_FILE", "GIT_LITERAL_PATHSPECS", "GIT_GLOB_PATHSPECS", "GIT_NOGLOB_PATHSPECS", "GIT_ICASE_PATHSPECS")
# How many links a path may go through, as on Linux: one that goes round leads to no file.
LINKS = 40
# In a folder apart, git reads no setting and no attribute of whoever runs it, but the ones the commits hold.
APART = {"GIT_CONFIG_GLOBAL": "/dev/null", "GIT_CONFIG_NOSYSTEM": "1", "GIT_ATTR_NOSYSTEM": "1"}
# A partial clone fetches an object it lacks, which writes in it and may run a program: by no protocol, it does not.
# The variable stands over a user's settings of the protocols.
UNFETCHED = {"GIT_ALLOW_PROTOCOL": "none"}


def git(where: Path, *args: str, given: str = "", apart: str | None = None, fetch: bool = True,
        limit: int = 10) -> subprocess.CompletedProcess | None:
    """Git run on a folder, its answer in bytes, or none when it cannot run: not installed, past its time in seconds,
    `limit`, or given a name that the system does not take, as one the locale's encoding cannot write. `apart` is for a
    folder that `aside` made: the commit whose attributes a merge takes, or nothing. With no `fetch`, an object that a
    partial clone lacks is not there."""
    # A commit is what its hash names, not what this clone alone puts in its place.
    env = {key: value for key, value in os.environ.items() if key not in ELSEWHERE} | {"GIT_NO_REPLACE_OBJECTS": "1"}
    if apart is not None:
        env = {key: value for key, value in env.items() if not key.startswith("GIT_") or key == "GIT_EXEC_PATH"} | APART
        env |= {"GIT_NO_REPLACE_OBJECTS": "1"}
        # A flag, and not the variable of that name: a git that does not know it fails, and does not merge without them.
        args = (*([f"--attr-source={apart}"] if apart else []), "-c", "core.attributesFile=/dev/null", *args)
    if not fetch:
        env |= UNFETCHED
    # A path of a commit is in UTF-8 whatever the system's encoding, which may not have its letters.
    words = [arg.encode("utf-8", "surrogateescape") for arg in args]
    try:
        # Its complaints are in the system's encoding, which Python may not take for its own: no one reads them.
        return subprocess.run(["git", "-C", str(where), *words], input=given.encode("utf-8"), stdout=subprocess.PIPE,
                              stderr=subprocess.DEVNULL, timeout=limit, env=env)
    except (OSError, ValueError, subprocess.TimeoutExpired):
        return None


def said(done: subprocess.CompletedProcess | None) -> str:
    """What git answered, as text; nothing when it did not run, or failed."""
    return done.stdout.decode("utf-8", "replace") if done is not None and done.returncode == 0 else ""


def home(root: Path) -> Path:
    """The folder of the root's git, which a root below its top, or a linked work tree, has elsewhere; the root, when
    git does not say."""
    done = git(root, "rev-parse", "--path-format=absolute", "--git-common-dir")
    return Path(os.fsdecode(done.stdout.removesuffix(b"\n"))) if said(done) else root


def aside(root: Path, folder: Path) -> bytes | None:
    """Makes a folder a bare repository with no commit, of the kind of the root's; the folder of the objects of the
    root's git, which it is to read beside its own, in the bytes git gives it. What is asked there takes nothing from the
    project's settings, and writes nothing in it. None when git does not make it."""
    store = git(root, "rev-parse", "--path-format=absolute", "--git-path", "objects")
    kind = said(git(root, "rev-parse", "--show-object-format")).strip()
    if not (said(store) and kind):
        return None
    made = git(folder, "init", "--bare", "--template=", f"--object-format={kind}", ".", apart="")
    return store.stdout.removesuffix(b"\n") if said(made) else None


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
        held = blobs(root / places.get(repo, "."), commit, [split(proof)[1] for proof in proofs])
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


def blobs(where: Path, commit: str, paths: list[str], apart: str | None = None) -> list[str | None] | None:
    """The text of each file as a commit holds it, its links followed inside the folder alone; none for one it does not
    hold, and none at all when git does not give what the commit lists, as in a partial clone."""
    files = found(where, commit.split("@", 1)[1], paths, apart)
    texts = None if files is None else objects(where, set(files.values()), apart)
    if texts is None:
        return None
    return [texts[files[path]].decode("utf-8", "replace") if path in files else None for path in paths]


def found(where: Path, name: str, paths: list[str], apart: str | None = None) -> dict[str, str] | None:
    """The object of the file that each path leads to in a commit; a path that leads to no file has none. The links are
    followed here, one of each path at a time: git's own way of following them takes the `.` of `./x` for a name."""
    files: dict[str, str] = {}
    left = {path: PurePosixPath(path).parts for path in paths}
    for _ in range(LINKS + 1):
        if not left:
            break
        if (held := listed(where, name, left.values(), apart)) is None:
            return None
        ends = {path: walked(parts, held) for path, parts in left.items()}
        files |= {path: end[0] for path, end in ends.items() if len(end) == 1}
        if (left := beyond(where, {path: end for path, end in ends.items() if len(end) == 3}, apart)) is None:
            return None
    return files


def beyond(where: Path, links: dict[str, tuple], apart: str | None = None) -> dict[str, tuple[str, ...]] | None:
    """The path that goes on from each link, by its target; none for a link to a path from the disk's root. No answer
    when git does not give one of the links."""
    if (targets := objects(where, {link for link, _, _ in links.values()}, apart)) is None:
        return None
    return {path: (*before, *targets[link].decode("utf-8", "surrogateescape").split("/"), *after)
            for path, (link, before, after) in links.items() if not targets[link].startswith(b"/")}


def listed(where: Path, name: str, paths: Iterable[tuple[str, ...]],
           apart: str | None = None) -> dict[str, list[str]] | None:
    """What a commit lists, in the folder's own tree, since the root may be below the top of its git, at each path that
    the paths given go through, were none a link: its mode, its kind and its object. None when git does not say."""
    ways = set()
    for parts in paths:
        way: tuple[str, ...] = ()
        for part in parts:
            way = way[:-1] if part == ".." else way if part in ("", ".") else (*way, part)
            ways.add("/".join(way))
    done = git(where, "ls-tree", "-t", "-z", name, "--", *(f"./{way}" for way in sorted(ways - {""})), apart=apart)
    if done is None or done.returncode:
        return None
    lines = (line.partition("\t") for line in done.stdout.decode("utf-8", "surrogateescape").split("\0"))
    return {way: what.split(" ") for what, _, way in lines}


def walked(parts: tuple[str, ...], held: dict[str, list[str]]) -> tuple:
    """Where a path leads in what a commit lists, up to its first link: to a file, its object alone; to a link, its
    object, the folder it is in and the parts after it; to no file of the folder, nothing."""
    way: tuple[str, ...] = ()
    kind, end = "tree", ()
    for n, part in enumerate(parts):
        if kind != "tree" or (part == ".." and not way):
            return ()
        if part in ("", "."):
            continue
        before, way = way, way[:-1] if part == ".." else (*way, part)
        mode, kind, one = held.get("/".join(way), ("", "", "")) if part != ".." else ("", "tree", "")
        if mode == "120000":
            return one, before, parts[n + 1:]
        end = (one,) if kind == "blob" else ()
    return end


def objects(where: Path, names: set[str], apart: str | None = None) -> dict[str, bytes] | None:
    """What git holds of each object, by its name; no answer when it does not give one."""
    asked = sorted(names)
    done = git(where, "cat-file", "--batch", given="".join(f"{name}\n" for name in asked), apart=apart) if asked else None
    out, held = done.stdout if done is not None and done.returncode == 0 else b"", {}
    for name in asked:
        head, _, out = out.partition(b"\n")
        words = head.split(b" ")
        if len(words) != 3:
            return None
        held[name], out = out[:int(words[2])], out[int(words[2]) + 1:]
    return held
