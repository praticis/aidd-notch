"""A git repository of planted commits for the check of a pull request: each commit is written byte by byte, so a test
fixes its subject, its body, its parents, its encoding and whether it carries a signature, and the check reads it as
git keeps it. The check itself runs as CI runs it, from this checkout's `tools/`, in the planted repository."""
import json
import subprocess
import sys
from pathlib import Path

from conftest import ENV

TOOL = Path(__file__).resolve().parents[1] / "tools" / "check_pull_request.py"
# Only its presence is the check's: whether it verifies is the ruleset's.
SIGNATURE = b"gpgsig -----BEGIN SSH SIGNATURE-----\n U1NIU0lHAAAAAQAAADMAAAALc3NoLWVkMjU1MTk=\n -----END SSH SIGNATURE-----\n"
WHO = b"A tester <tester@example.com> 1700000000 +0000"
# An item and an item left, whose ids a subject may not name.
ROADMAP = '[[item]]\nid = "N7"\ntitle = "A thing"\n\n[[left]]\nid = "P1"\nwas = "A thing before"\n'


def git(root, *args, stdin=None):
    return subprocess.run(["git", "-C", str(root), *args], env=ENV, input=stdin, capture_output=True,
                          check=True).stdout.decode().strip()


class Planted:
    """A repository with a signed root, `docs: start`, whose tree holds a roadmap; each commit planted on it."""

    def __init__(self, root: Path):
        self.root = root
        root.mkdir(parents=True)
        git(root, "init", "-q", "-b", "main")
        (root / "roadmap").mkdir()
        (root / "roadmap" / "a.toml").write_text(ROADMAP, encoding="utf-8")
        git(root, "add", "-A")
        self.tree = git(root, "write-tree")
        self.base = self.commit(b"docs: start", parents=())

    def commit(self, message: bytes, parents=None, signed=True, encoding=None) -> str:
        parents = (self.base,) if parents is None else parents
        head = [b"tree " + self.tree.encode(), *(b"parent " + parent.encode() for parent in parents),
                b"author " + WHO, b"committer " + WHO]
        head += [b"encoding " + encoding] if encoding else []
        raw = b"\n".join(head) + b"\n" + (SIGNATURE if signed else b"") + b"\n" + message.rstrip(b"\n") + b"\n"
        return git(self.root, "hash-object", "-t", "commit", "-w", "--stdin", stdin=raw)

    def merge(self, message: bytes, signed=True) -> str:
        """A merge of a side commit into the root, whose own subject passes, under the subject given."""
        side = self.commit(b"feat: work on a side branch")
        return self.commit(message, parents=(self.base, side), signed=signed)

    def written(self, line: str):
        # The subject git writes for a merge of a side commit, fetched as `git merge` or `git pull` hands it on.
        side = self.commit(b"feat: work on a side branch")
        git(self.root, "update-ref", "refs/heads/main", self.base)
        fetched = self.root.parent / "fetched"
        fetched.write_text(f"{side}\t\t{line.format(side=side)}\n", encoding="utf-8")
        subject = git(self.root, "fmt-merge-msg", "--file", str(fetched)).splitlines()[0]
        return subject, self.commit(subject.encode(), parents=(self.base, side))

    def at(self, sha: str):
        """The working copy's HEAD, detached at a commit, as CI's checkout of a pull request's test merge."""
        git(self.root, "update-ref", "--no-deref", "HEAD", sha)

    def event(self, payload) -> str:
        path = self.root.parent / f"event-{abs(hash(json.dumps(payload, sort_keys=True)))}.json"
        path.write_text(payload if isinstance(payload, str) else json.dumps(payload), encoding="utf-8")
        return str(path)

    def pull_request(self, head: str, title="feat: check a pull request", state="open") -> str:
        return self.event({"pull_request": {"head": {"sha": head}, "title": title, "state": state}})


def check(root, *args):
    """The check, run from a repository's root as CI runs it: its exit code and all it printed."""
    result = subprocess.run([sys.executable, str(TOOL), *args], cwd=root, env=ENV, capture_output=True, text=True)
    return result.returncode, result.stdout + result.stderr
