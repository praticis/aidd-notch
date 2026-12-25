"""What a range `A..B` adds after the commit a closing of its own names: `B` is the head of the work, and `A` the branch
it is to enter. A closing is the range's own when a commit of the range gave it the commits it names at `B`, or took it
out before it came back. Of each, whatever commit it names, one of old work too, the head or the base holds it; the
closing did not take the place of another the range wrote; and each commit beyond that one and beyond `A` changes only
states and pages, or is a merge as git makes it alone, outside the pages. One whose commits are all another repository's
is said and not judged. The whole repository counts, not the root's folder alone.

Git is asked in a folder apart, a bare repository that only reads the project's objects: there no setting, attribute or
program of whoever runs it changes an answer, no branch passes for a hash, and what git writes to make a merge again is
gone with the folder. What git does not say is a refusal, never a pass."""
from __future__ import annotations

import re
import tomllib
from collections.abc import Iterable
from dataclasses import dataclass, field
from pathlib import Path
from posixpath import normpath

from aidd_notch import repos
from aidd_notch.findings import Finding
from aidd_notch.model import FORMS
from aidd_notch.store import SETTINGS, Refused, Settings, told as settled

# A state as the tool writes one: the file of an item, right in the folder.
STATE = re.compile(rf"({FORMS['id']})\.toml")
# A hash as a closing gives it, and a whole one as git says it.
GIVEN, WHOLE = re.compile(r"[0-9a-f]{7,40}"), re.compile(r"[0-9a-f]{40}(?:[0-9a-f]{24})?")
# The modes of a link and of a submodule's commit, which no folder makes the tool's.
LINKS = ("120000", "160000")
UNJUDGED = "nothing is judged: "
# What a git that gives no answer may lack, by the command.
NEEDS = {"merge-tree": ": a merge made again takes git 2.41 or newer, every object of its two sides, which a partial clone "
                       "may lack, and no more than 10 seconds",
         "rev-list": ": a history of millions of commits may take it more than a minute",
         "rev-parse": ": git is missing, or the project is in no repository, or git refuses its folder, as one of "
                      "another owner: `git status` there says which"}
# How long, in seconds, git is given to list a whole history: one of a million commits may take it ten.
LONG = 60
LACKS = "git did not give each state of the range: a partial clone may lack them"


@dataclass
class Judged:
    """What was asked of a range, by the state of each closing it writes: those judged; those whose commits are all
    another repository's; and what was found of the first."""
    judged: list[str] = field(default_factory=list)
    elsewhere: list[str] = field(default_factory=list)
    found: list[Finding] = field(default_factory=list)


@dataclass
class Range:
    """A range to judge: the folder apart, where git is asked; its base and its head, each a whole hash; the folders of
    the states that `notch.toml` gives at the two, the head's last, and the head's of the pages, from the top of the
    repository; the place of each repository declared; the parents of each commit of the range; those commits, and the
    ones of them that touch a state, the last first; the commits each closing names, by commit and by item;
    the whole hash of each hash named; those that neither end holds; the closings the range had written at each commit;
    and what each commit was found to add."""
    apart: Path
    base: str
    head: str
    states: list[str]
    pages: str
    places: dict[str, str]
    parents: dict[str, list[str]] = field(default_factory=dict)
    commits: list[str] = field(default_factory=list)
    touched: list[str] = field(default_factory=list)
    closings: dict[str, dict[str, list[str] | None]] = field(default_factory=dict)
    whole: dict[str, str | None] = field(default_factory=dict)
    lost: set[str] = field(default_factory=set)
    wrote: dict[str, frozenset] = field(default_factory=dict)
    seen: dict[str, list[tuple[str, dict]]] = field(default_factory=dict)


def ask(where: Path, *args: str, codes: tuple[int, ...] = (0,), **how) -> str:
    """Git's answer, when its exit is one of those expected: any other, and no run at all, is no answer."""
    done = repos.git(where, *args, **how)
    if done is None or done.returncode not in codes:
        raise Refused(f"{UNJUDGED}git gave no answer to `{args[0]}`{NEEDS.get(args[0], '')}")
    return done.stdout.decode("utf-8", "surrogateescape")


def sides(root: Path, span: str) -> tuple[str, str]:
    """The base and the head of a range, each the one commit its side names in the project's git, which must hold the
    whole history."""
    base, _, head = span.partition("..")
    if not (base and head) or head.startswith(".") or "-" in (base[0], head[0]):
        raise Refused(f"{UNJUDGED}{span!a} is no range `A..B`: `A` is the branch the work is to enter, and `B` its head")
    if (shallow := ask(root, "rev-parse", "--is-shallow-repository").strip()) != "false":
        raise Refused(f"{UNJUDGED}this clone is shallow, and hides the history a closing is judged by: fetch all of it "
                      "first" if shallow == "true" else f"{UNJUDGED}git does not say whether this clone is shallow")
    found = []
    for side in (base, head):
        name = repos.said(repos.git(root, "rev-parse", "--verify", "--quiet", "--end-of-options", f"{side}^{{commit}}",
                                    fetch=False))
        if not WHOLE.fullmatch(name.strip()):
            raise Refused(f"{UNJUDGED}{side!a} names no one commit in the root's git")
        found.append(name.strip())
    return found[0], found[1]


def judge(root: Path, apart: Path, base: str, head: str) -> Judged:
    """Each closing the range writes, judged by the commits of the root's repository it names, or said as not judged."""
    top = ask(root, "rev-parse", "--show-prefix").removesuffix("\n")
    given = given_at(apart, head, top, True)
    before = given_at(apart, base, top, False) or given
    folders = [f"{top}{folder}/" for folder in dict.fromkeys((before.layout.state, given.layout.state))]
    # The root's git may be declared by its top, when the root is below it.
    places = {name: "." if normpath(top + place) == "." else place for name, place in given.repos}
    told = Range(apart, base, head, folders, f"{top}{given.layout.pages}/", places)
    read(told)
    said = Judged()
    for item, commits in told.closings[head].items():
        if not commits or not (gave(told, item) or taken(told, item)):
            continue
        rel, named = f"{given.layout.state}/{item}.toml", roots(told, commits)
        if not named:
            said.elsewhere.append(rel)
        else:
            said.judged.append(rel)
            said.found += followed(told, item, rel, named)
    return said


def given_at(apart: Path, rev: str, top: str, strict: bool) -> Settings | None:
    """What the project's `notch.toml` gives at a commit, today's folders when it holds none. At the head, one that does
    not read, or is not in shape, is a refusal; at the base, nothing: the head may be what mends it."""
    if not ask(apart, "ls-tree", "-z", rev, "--", f"{top}{SETTINGS}", apart=""):
        return Settings()
    texts = repos.blobs(apart, f"@{rev}", [f"{top}{SETTINGS}"], apart="")
    given, found = settled(texts[0]) if texts and texts[0] is not None else (None, [])
    if given is None or found:
        if strict:
            raise Refused(f"{UNJUDGED}`{SETTINGS}` at the range's head does not read, or is not in shape, and says where "
                          f"the state is{':' if found else ''}", found)
        return None
    return given


def reached(told: Range, tips: Iterable[str], until: Iterable[str] = ()) -> set[str]:
    """The commits given and all that came before them, but for those of `until` and what only they reach. Git's own
    `^A` goes by the commits' dates, and with a clock that was behind it may list what `A` reaches."""
    found, left = set(), list(tips)
    while left:
        if (sha := left.pop()) not in found and sha not in until:
            found.add(sha)
            left += told.parents.get(sha, [])
    return found


def read(told: Range) -> None:
    """The closings of the range, at its two ends, at each commit of it that touches a state and at the parents of
    each; and what git knows of the commits they name. Each state is asked of git once."""
    lines = ask(told.apart, "rev-list", "--topo-order", "--parents", told.head, told.base, "--", apart="", limit=LONG)
    told.parents = {sha: parents for sha, *parents in map(str.split, lines.splitlines())}
    held, within = set(told.parents), reached(told, [told.head]) - reached(told, [told.base])
    told.commits = [sha for sha in told.parents if sha in within]
    told.parents = {sha: told.parents[sha] for sha in told.commits}
    touched = ask(told.apart, "rev-list", "--topo-order", "--full-history", told.head, f"^{told.base}", "--",
                  *(f":(literal){folder}" for folder in told.states), apart="").split()
    told.touched = [sha for sha in touched if sha in within]
    revs = dict.fromkeys([told.base, told.head, *told.touched, *(old for sha in told.touched for old in told.parents[sha])])
    entries = {rev: listed(told, rev) for rev in revs}
    whole(told, entries[told.base], entries[told.head])
    olds = anywhere(told)
    blobs = {blob for at in entries.values() for _, blob in at.values() if blob} | {blob for _, blob in olds}
    if (texts := repos.objects(told.apart, blobs, apart="")) is None:
        raise Refused(f"{UNJUDGED}{LACKS}")
    moved = {entry[1]: item for item, entry in entries[told.head].items() if entries[told.base].get(item) != entry}
    named = {blob: closing(raw, moved.get(blob)) for blob, raw in texts.items()}
    told.closings = {rev: {item: named.get(blob) for item, (_, blob) in at.items()} for rev, at in entries.items()}
    known(told, {one for commits in named.values() for one in own(told, commits)}, held)
    told.wrote = written(told, keys(told, ((item, named[blob]) for item, blob in olds)))


def listed(told: Range, rev: str) -> dict[str, tuple[str, str]]:
    """The state of each item a commit lists: its mode and its object. Before the head, a state may be in the folder of
    either end."""
    found = {}
    for folder in told.states[-1:] if rev == told.head else told.states:
        out = ask(told.apart, "ls-tree", "-z", rev, "--", folder, apart="")
        for meta, _, name in (line.partition("\t") for line in out.split("\0") if line):
            mode, kind, blob = meta.split(" ")
            if kind != "tree" and (item := STATE.fullmatch(name.removeprefix(folder))):
                found[item[1]] = (mode, blob if kind == "blob" else "")
    return found


def anywhere(told: Range) -> list[tuple[str, str]]:
    """Each file of the base, in any folder, that has a state's name: its item and its object."""
    lines = (line.partition("\t") for line in ask(told.apart, "ls-tree", "-r", "-z", told.base, "--", apart="").split("\0"))
    return [(item[1], meta.split(" ")[2]) for meta, _, name in lines
            if (item := STATE.fullmatch(name.rpartition("/")[2])) and " blob " in meta]


def whole(told: Range, before: dict, now: dict) -> None:
    """Refuses a head whose folder of the states is no folder, or where a state the base has not is a link or a
    submodule's: each could hide a closing."""
    held = repos.listed(told.apart, told.head, [tuple(told.states[-1].split("/"))], apart="")
    if held is None:
        raise Refused(f"{UNJUDGED}git gave no answer to `ls-tree`")
    # Git lists what is beside each folder of the way too.
    if any(what[1] != "tree" for way, what in held.items() if way and told.states[-1].startswith(f"{way}/")):
        raise Refused(f"{UNJUDGED}the state's folder at the range's head is no folder, and could hide a closing")
    if hidden := sorted(item for item, entry in now.items() if entry[0] in LINKS and before.get(item) != entry):
        raise Refused(f"{UNJUDGED}a state at the range's head is a link or a submodule's, and could hide a closing: "
                      f"{', '.join(hidden)}")


def closing(raw: bytes, item: str | None) -> list[str] | None:
    """The commits the closing of a state names; none with no closing, or with one of no shape, which `check` finds. A
    state that does not read says nothing, but for one the head has of its own, which could hide a closing."""
    try:
        shut = tomllib.loads(raw.decode("utf-8")).get("closed")
        given = shut.get("commits") if isinstance(shut, dict) else None
        # A number in hexadecimal may have more digits than Python writes.
        return [str(one) for one in given] if isinstance(given, list) and given else None
    except (ValueError, RecursionError) as error:
        if item is None:
            return None
        raise Refused(f"{UNJUDGED}the state of {item} at the range's head does not read, and could hide a closing "
                      f"({str(error)!a})") from None


def own(told: Range, commits: list[str] | None) -> list[str]:
    """The hashes, among the commits a closing names, of the root's repository: of one declared nowhere too."""
    return [one for repo, _, one in (commit.partition("@") for commit in commits or []) if told.places.get(repo, ".") == "."]


def known(told: Range, named: set[str], held: set[str]) -> None:
    """The one commit each hash begins, by its digits alone; none for one in no form of a hash, or that begins no commit
    or more than one. Then which of them are lost: one not among those the head or the base holds, or that git does not
    know."""
    hashes = sorted(one for one in named if GIVEN.fullmatch(one))
    lines = ask(told.apart, "cat-file", "--batch-check=%(objectname) %(objecttype)", apart="",
                given="".join(f"{one}^{{commit}}\n" for one in hashes)).splitlines() if hashes else []
    told.whole = {one: line.split()[0] for one, line in zip(hashes, lines) if line.endswith(" commit")}
    told.lost = set(told.whole.values()) - held | named - set(told.whole)


def roots(told: Range, commits: list[str] | None) -> list[str]:
    """The commits of the root's repository that a closing names, each whole when git knows it: two hashes of one commit
    are one."""
    return [told.whole.get(one, one) for one in own(told, commits)]


def keys(told: Range, given: Iterable[tuple[str, list[str] | None]]) -> set[tuple[str, tuple[str, ...]]]:
    """The closings among the states given, each by its item and the commits of the root's repository it names."""
    return {(item, tuple(roots(told, commits))) for item, commits in given if commits}


def written(told: Range, theirs: set) -> dict[str, frozenset]:
    """By commit of the range, the closings that it, or one before it in the range, wrote. One the base has, in any folder,
    is the base's, as when the project's own moves. One that a parent had under an id, and the commit has no more, only
    changed its id, unless the range wrote that one."""
    wrote: dict[str, frozenset] = {}
    for sha in reversed(told.commits):
        olds = told.parents[sha]
        wrote[sha] = frozenset().union(*(wrote.get(old, ()) for old in olds))
        if sha in told.touched:
            now = keys(told, told.closings[sha].items())
            had = set().union(*(keys(told, told.closings[old].items()) for old in olds))
            moved = {commits for _, commits in had - wrote[sha] - now}
            wrote[sha] |= {one for one in now - had - theirs if one[1] not in moved}
    return wrote


def gave(told: Range, item: str) -> str | None:
    """The last commit of the range that gave an item's closing the commits of the root's repository it names now, when no
    parent of it had them; for a closing that names none, the ones it names. None when the closing came from the base, or
    kept its own while another repository's was corrected, or was written whole. A merge that kept what one of its sides
    had gave it nothing."""
    def names(rev: str) -> list[str]:
        commits = told.closings[rev].get(item) or []
        return roots(told, commits) or commits
    now = names(told.head)
    return next((sha for sha in told.touched if names(sha) == now and all(names(old) != now for old in told.parents[sha])),
                None)


def taken(told: Range, item: str) -> bool:
    """Whether a commit of the range took out a closing of an item that has one in the base: each parent of the commit had
    one, and one of them a closing the range did not write, or that took the place of such a one. A merge that kept what
    the base did, which took it out and closed again, took nothing."""
    def shut(rev: str) -> bool:
        return bool(told.closings[rev].get(item))
    opened = {rev for rev in told.closings if not shut(rev)}

    def theirs(rev: str) -> bool:
        return any((item, tuple(roots(told, told.closings[old][item]))) not in told.wrote.get(old, ())
                   for old in reached(told, [rev], opened) & set(told.closings))
    return shut(told.base) and any(not shut(sha) and all(map(shut, told.parents[sha])) and any(map(theirs, told.parents[sha]))
                                   for sha in told.touched)


def followed(told: Range, item: str, rel: str, named: list[str]) -> list[Finding]:
    """What is found of a closing of the range: that the head does not hold a commit it names, and then nothing more can
    be told; that it took the place of another; and what each commit beyond those it names adds of its own."""
    if lost := [one for one in named if one in told.lost]:
        return [Finding("closing-commit-lost", rel, {"closed": ""}, {"commits": lost})]
    over = [Finding("closing-written-over", rel, {"closed": ""})] if replaced(told, item) else []
    before = reached(told, named)
    return over + [Finding(code, rel, {"closed": ""}, params) for sha in reversed(told.commits) if sha not in before
                   for code, params in added(told, sha)]


def replaced(told: Range, item: str) -> bool:
    """Whether the closing took the place of another that the range wrote, as `close --again --commit` leaves it and a
    first `close` never does. One the base had is corrected so, when its proof moved: it was attested before."""
    last = gave(told, item)
    before = {old: roots(told, told.closings[old].get(item)) for old in told.parents[last]} if last else {}
    return any(one and (item, tuple(one)) in told.wrote.get(old, ()) for old, one in before.items())


def added(told: Range, sha: str) -> list[tuple[str, dict]]:
    """What a commit adds of its own, as a code and its parameters; nothing when it changes only states and pages, or is
    a merge of two as git makes it alone. Two closings of a range share the commits after them: each is judged once."""
    if sha not in told.seen:
        parents = told.parents[sha]
        code, paths = (("merge-after-closing", merged(told, sha, *parents)) if len(parents) == 2 else
                       ("work-after-closing", changed(told, sha, parents)))
        told.seen[sha] = [(code, {"commit": sha, "paths": paths})] if paths else []
    return told.seen[sha]


def changed(told: Range, sha: str, parents: list[str]) -> list[str]:
    """What a commit that is no merge of two changes from its first parent, or holds when it has none, and is neither a
    page nor a state as the tool writes one. A merge of more that changes nothing of its first may drop another's."""
    olds = parents or [ask(told.apart, "mktree", apart="").strip()]
    each = ([name for name, modes in differing(told, old, sha) if not drawn(told, name, modes) and (
        link(modes) or not STATE.fullmatch(inside(told.states[-1], name)))] for old in olds)
    return next(filter(None, each), [])


def merged(told: Range, sha: str, ours: str, theirs: str) -> list[str]:
    """The files, outside the pages, that git leaves unmerged when it makes a merge again, or in which its tree is not
    the commit's. A file left unmerged counts by itself: a side taken whole may leave the tree git writes. The attributes
    are those of the branch merged into, as when the merge was made."""
    out = ask(told.apart, "merge-tree", "--write-tree", "--allow-unrelated-histories", "--name-only",
              "--no-messages", "-z", ours, theirs, codes=(0, 1), apart=ours)
    tree, *unmerged = out.rstrip("\0").split("\0")
    if not WHOLE.fullmatch(tree):
        raise Refused(f"{UNJUDGED}git gave no tree for the merge {sha[:7]}")
    left = [name for name in unmerged if not drawn(told, name)]
    return list(dict.fromkeys(left + [name for name, modes in differing(told, tree, sha) if not drawn(told, name, modes)]))


def differing(told: Range, old: str, new: str) -> list[tuple[str, list[str]]]:
    """The entries that differ between two trees, each by its name from the top, with its mode in the one and in the
    other: a submodule's too, since no `.gitmodules` is read here; a name moved is the old one and the new."""
    raw = ask(told.apart, "diff-tree", "-r", "--raw", "-z", "--no-renames", old, new, "--", apart="").split("\0")
    return [(name, meta.lstrip(":").split()[:2]) for meta, name in zip(raw[0::2], raw[1::2])]


def link(modes: list[str]) -> bool:
    """Whether an entry is, or was, a link or a submodule's."""
    return bool(set(LINKS).intersection(modes))


def inside(folder: str, name: str) -> str:
    """A name's path inside a folder, by its case too; nothing for a name outside it."""
    return name[len(folder):] if name.startswith(folder) else ""


def drawn(told: Range, name: str, modes: list[str] | tuple = ()) -> bool:
    """Whether an entry is one `check` holds to what the data generates: a file under the pages, with no name that
    starts with a dot, which `check` does not look at."""
    rest = inside(told.pages, name)
    return bool(rest) and not link(modes) and not any(part.startswith(".") for part in rest.split("/"))
