"""The check of a pull request's commits and title against the rule on commits that `AGENTS.md` gives every change.

A commit that is no merge has a one-line subject `type: words`, of one of the types below and no scope, with no body,
and names no item of this roadmap; a merge keeps the subject git or GitHub writes; every commit carries a signature;
and a pull request's title keeps the rule of a subject. In CI it reads the event of a pull request and checks the
commits of its test merge; on a machine, a range, which a test plants too. It reads git and the roadmap, and runs
nothing else. It exits 0 when all keep the rule, 1 with a refusal, and 2 when it could not check: it fails closed.

    python tools/check_pull_request.py --event "$GITHUB_EVENT_PATH"
    python tools/check_pull_request.py --range upstream/main..HEAD [--title "feat: …"]
    python tools/check_pull_request.py --range <rev>        each commit of its history, down to the root
"""
import argparse
import json
import re
import subprocess
import sys
import tomllib
from pathlib import Path

TYPES = ("feat", "fix", "docs", "test", "chore", "ci", "refactor")
SUBJECT = re.compile(rf"^(?:{'|'.join(TYPES)}): \S")
EXAMPLE = "for example `feat: check a pull request's title`"
MERGE_EXAMPLE = "for example `Merge branch 'main'`"
# The subjects git writes for a merge, and GitHub's; a name of a ref has no space and may have a `'`, a revision may
# have a space, and `git merge side~1` writes `'side' (early part)`. A free subject is refused, and so are the pulls
# free words cannot be told from: from a path with a space, or with no branch from a path with no `/` (`git pull sub`).
REF, REV = r"'\S+'(?: \(early part\))?", r"'[^']+'"


def listed(name):
    return rf"{name}(?:, {name})*(?:,? and {name})?"


GROUP = (rf"(?:(?:remote-tracking branch(?:es)?|branch(?:es)?|tags?) {listed(REF)}(?: of \S+)?"
         rf"|commits? {listed(REV)}(?: of \S+)?)")
MERGE = re.compile(rf"^Merge (?:pull request #\d+ from \S+|{GROUP}(?:(?:, |;? and |; ){GROUP})*|\S*/\S*)"
                   rf"(?: into \S+)?$")


class Unchecked(Exception):
    """What keeps the check from checking: it says so and exits 2, never 0."""


def git(*args):
    result = subprocess.run(["git", *args], capture_output=True)
    if result.returncode:
        raise Unchecked(f"git {' '.join(args)}: {result.stderr.decode('utf-8', 'replace').strip()}")
    return result.stdout


def ids():
    """The ids of the items of the roadmap, and of those left, which a subject may not name: the roadmap at the top of
    the repository whose commits are checked, from wherever the check runs."""
    top = Path(git("rev-parse", "--show-toplevel").decode().strip())
    files = sorted((top / "roadmap").glob("*.toml"))
    if not files:
        raise Unchecked(f"no roadmap/*.toml at the top of the repository, {top}, to read the items' ids from")
    found = set()
    for path in files:
        data = tomllib.loads(path.read_text(encoding="utf-8"))
        found |= {entry["id"] for key in ("item", "left") for entry in data.get(key, [])}
    return found


def naming(names):
    """An id as a whole word, in any case; a `-` ends a word, so that `N7-2` names N7, and `UTF-8` names nothing."""
    alternatives = "|".join(sorted(map(re.escape, names), key=len, reverse=True)) or "(?!)"
    return re.compile(rf"(?<!\w)(?:{alternatives})(?!\w)", re.IGNORECASE)


def subject_faults(subject, body, names):
    faults = []
    if not SUBJECT.match(subject):
        faults.append(f"the subject is not `type: words`, with a type of {', '.join(TYPES)} and no scope")
    if body.strip():
        faults.append("a body, a trailer or a second line: the rule is one line and no more")
    named = names.search(subject)
    if named:
        faults.append(f"it names an item, {named[0]}: name the capability, never an item's id")
    return faults


def decoded(head, message):
    """The message as text, or None when it is not UTF-8: by the commit's own `encoding`, or by its bytes."""
    for line in head.split(b"\n"):
        if line.startswith(b"encoding ") and line[9:].strip().lower() not in (b"utf-8", b"utf8"):
            return None
    try:
        return message.decode("utf-8")
    except UnicodeDecodeError:
        return None


def faults(raw, names):
    """What of a commit, as git keeps it, breaks the rule, its subject, and an example of its kind: a merge's by its
    parents, not by its subject."""
    head, _, message = raw.partition(b"\n\n")
    keys = [line.split(b" ", 1)[0] for line in head.split(b"\n") if not line.startswith(b" ")]
    merge = keys.count(b"parent") > 1
    example = MERGE_EXAMPLE if merge else EXAMPLE
    found = [] if any(key.startswith(b"gpgsig") for key in keys) else ["no signature: sign each commit"]
    text = decoded(head, message)
    if text is None:
        return found + ["a message that is not UTF-8: write it in UTF-8"], "", example
    subject, _, body = text.partition("\n")
    if merge:
        merged = [] if MERGE.match(subject) else ["a merge subject git does not write: keep git's own"]
        return found + merged, subject, example
    return found + subject_faults(subject, body, names), subject, example


def check(shas, title, names):
    """A line for each refusal, each naming its commit, or the title, and the right form."""
    lines = []
    for sha in shas:
        found, subject, example = faults(git("cat-file", "commit", sha), names)
        lines += [f"{sha[:7]} {subject!r}: {fault}; {example}" for fault in found]
    if title is not None:
        lines += [f"the title {title!r}: {fault}; {EXAMPLE}" for fault in subject_faults(title, "", names)]
    return lines


def whole():
    """A history needs all of it, a range's too: a shallow clone would stop short of a commit and say nothing."""
    if git("rev-parse", "--is-shallow-repository").strip() == b"true":
        raise Unchecked("a shallow clone: the check needs the whole history (`git fetch --unshallow`, or a checkout "
                        "with fetch-depth: 0)")


def commits(spec):
    try:
        return git("rev-list", spec).decode().split()
    except Unchecked as error:
        raise Unchecked(f"the range {spec} does not resolve: {error}") from None


def from_range(spec, title, names):
    if spec.startswith("-"):
        raise Unchecked(f"the range {spec} would reach git as an option: give A..B, or one rev")
    whole()
    shas = commits(spec)
    if not shas:
        print("no commit in the range")
    elif ".." not in spec:
        print("root " + " ".join(git("rev-list", "--max-parents=0", spec).decode().split()))
    return shas, check(shas, title, names)


def pull_request(path):
    """The pull request of an event, or None when the event is of no pull request; an event not read, or of a shape
    GitHub does not write, fails closed."""
    try:
        event = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as error:
        raise Unchecked(f"the event {path} is not read: {error}") from None
    if not isinstance(event, dict):
        raise Unchecked(f"the event {path} is not read: no object")
    pull = event.get("pull_request")
    if pull is None:
        return None
    if not isinstance(pull, dict):
        raise Unchecked("the event's pull request is not an object")
    head = pull.get("head")
    if not isinstance(head, dict) or not isinstance(head.get("sha"), str) or not head["sha"]:
        raise Unchecked("the event names no head of the pull request")
    if not isinstance(pull.get("title"), str):
        raise Unchecked("the event names no title of the pull request")
    return pull


def from_event(path, names):
    """The commits of a pull request, those its test merge brings in: GitHub checks out a merge of its head into the
    base, and a run that raced an edit may hold an older one, which is said, not checked."""
    pull = pull_request(path)
    if pull is None:
        print("nothing to check: the event is of no pull request")
        return [], []
    if pull.get("state") == "closed":
        print("the pull request is closed: nothing to check")
        return [], []
    whole()
    parents = git("rev-list", "--parents", "-n", "1", "HEAD").decode().split()
    if len(parents) != 3:
        raise Unchecked("HEAD has not two parents: it is no test merge of a pull request")
    head = pull["head"]["sha"]
    if parents[2] != head:
        raise Unchecked(f"the test merge's second parent, {parents[2][:7]}, is not the head of the pull request, "
                        f"{head[:7]}: run the job again")
    shas = commits(f"{parents[1]}..{parents[2]}")
    if not shas:
        raise Unchecked("no commit in the pull request")
    return shas, check(shas, pull["title"], names)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--event", help="the event of a pull request, as GitHub writes it")
    mode.add_argument("--range", help="A..B, the commits of B not in A; or one rev, its whole history")
    parser.add_argument("--title", help="a pull request's title, checked with a range")
    args = parser.parse_args(argv)
    try:
        names = naming(ids())
        shas, refusals = (from_event(args.event, names) if args.event
                          else from_range(args.range, args.title, names))
    except Unchecked as error:
        print(f"not checked: {error}", file=sys.stderr)
        return 2
    for line in refusals:
        print(line)
    if shas:
        print(f"checked {len(shas)} commit(s)")
    return 1 if refusals else 0


if __name__ == "__main__":
    sys.exit(main())
