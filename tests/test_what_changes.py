"""What a project written for the version before has to change, once each: what `check` says of it now, and the change
that leaves it with no finding. What is not here answers as before, byte by byte on the pages of the first example. What
a closing asks more of its commits is in `test_commit_proofs.py`."""
import pytest
from conftest import ask, swap
from two import declare

from aidd_notch import ops


def repos(root, name, old, new):
    swap(root, f"cards/{name}.toml", f"repos = {old}", f"repos = {new}")


CHANGES = [
    ("a repository's path in another form than its one", lambda root: declare(root, {"shelf": ".", "lib": "./lib"}),
     {"out-of-form"}, lambda root: declare(root, {"shelf": ".", "lib": "lib"})),
    ("two names of the root's repository", lambda root: declare(root, {"shelf": ".", "main": "."}), {"repo-root-twice"},
     lambda root: declare(root, {"shelf": "."})),
    ("no name of the root's repository", lambda root: (declare(root, {"shelf": "../shelf"})), {"repo-root-undeclared"},
     lambda root: declare(root, {"shelf": "."})),
    ("a card that does not name the root's repository",
     lambda root: (declare(root, {"shelf": ".", "lib": "../lib"}), repos(root, "B3", '["shelf"]', '["lib"]')),
     {"proof-repo-not-named"}, lambda root: repos(root, "B3", '["lib"]', '["shelf", "lib"]')),
    ("a proof in a folder declared, which is no repository of its own",
     lambda root: declare(root, {"shelf": ".", "books": "src/books"}), {"proof-repo-inner"},
     lambda root: declare(root, {"shelf": "."})),
    ("a closing with two commits of its repository",
     lambda root: swap(root, "state/B1.toml", '["shelf@3f9c2ab"]', '["shelf@3f9c2ab", "shelf@5b1e7d0"]'),
     {"closing-commits"}, lambda root: ops.close(root, "B1", None, None, ["shelf@5b1e7d0"], again=True)),
]


@pytest.mark.parametrize("before, codes, way", [case[1:] for case in CHANGES], ids=[case[0] for case in CHANGES])
def test_what_changes_for_a_project_of_today(project, capsys, known, before, codes, way):
    before(project)
    ask(project, capsys, "render")
    assert {f.code for f in ops.check(project)[1]} == codes
    way(project)
    assert ask(project, capsys, "render")[0] == 0 and ops.check(project)[1] == []
