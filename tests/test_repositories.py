"""The repository of each proof, by the data alone: the form of a proof and of a repository's path, the one a card names
for each proof, and the one way to write a proof that is in the folder of another."""
import pytest
from conftest import ask, put, swap, written
from two import API, BESIDE, carded, close, committed, declare, ticked

from aidd_notch import ops
from aidd_notch.findings import say


def found(root):
    """The findings of the data, not of the pages: code, place and parameters."""
    return [(f.code, f.place, f.params) for f in ops.check(root)[1] if f.kind != "page"]


@pytest.mark.parametrize("proof", ["lib:../x", "lib:/x", "lib:a/../x", "lib:.git/x", "lib:sub/.GIT/x", "lib:a:b",
                                   "lib:", ":x", "C:/x", "lib :x", "a b"])
def test_a_proof_names_its_repository(project, proof):
    """A proof is a path of the project, or a repository's name, a colon and a path with the same form inside it."""
    declare(project, BESIDE)
    carded(project, ["shelf", "lib"], ([proof], []))
    at = {"step": "1", "key": "proof", "entry": "1"}
    assert found(project) == [("out-of-form", at, {"form": "proof", "text": proof})]
    carded(project, ["shelf", "lib"], (["lib:a.md", "lib:./a//b.md", "lib:préstamos/x-1.md", "./docs//a.md"], []))
    assert found(project) == []


def test_a_file_to_read_has_no_repository(project):
    declare(project, BESIDE)
    path = project / "cards" / "B2.toml"
    path.write_text(path.read_text(encoding="utf-8").replace('path = "docs/', 'path = "lib:docs/'), encoding="utf-8")
    assert [(f.code, f.params["form"]) for f in ops.check(project)[1]] == [("out-of-form", "path")]


@pytest.mark.parametrize("path, fits", [(path, True) for path in (
    ".", "..", "../..", "../lib", "../../a/b", "sub", "sub/deep", ".hidden", "../.github", "a..b", "préstamos")] + [
    (path, False) for path in ("./x", "a/../x", "a/..", "../", "sub/", "a//b", "...", ".../x", "a/./b", "/srv/x", ".git",
                               "../.git", "a/.GIT./b", "C:/x", "a b", "..x/../y", "../../.")])
def test_a_repository_path_has_one_form(project, path, fits):
    """Up first, then down, each folder in one way: `..` is the repository around the project, whatever its folder's name."""
    declare(project, {"shelf": "." if path != "." else "../x", "lib": path})
    said = [(f.code, f.place, f.params) for f in ops.check(project)[1] if f.file == "notch.toml"]
    assert said == ([] if fits else [("out-of-form", {"repo": "2", "key": "path"}, {"form": "repo-path", "text": path})])


def test_one_repository_is_the_root_s(project, capsys):
    declare(project, {"shelf": ".", "other": "."})
    assert [say(f) for f in ops.check(project)[1]] == [
        "notch.toml: two repositories have the path `.`: only one is the root's"]
    assert ask(project, capsys, "render")[0] == 2


SUB = {"shelf": ".", "sub": "sub"}
UP = {"shelf": ".", "up": "..", "lib": "../lib"}
DEEP = {"shelf": ".", "lib": "../lib", "deep": "../lib/deep", "one": "a", "two": "a/b", "three": "a/b/c"}
CARDS = [
    ("each in its place", BESIDE, ["shelf", "lib"], ["docs/a.md", "lib:a.md"], []),
    ("not declared", BESIDE, ["shelf", "lib"], ["site:a.md"],
     ["names the repository site, which `notch.toml` does not declare"]),
    ("with no `[[repo]]`", {}, ["shelf"], ["lib:a.md"],
     ["names the repository lib, which `notch.toml` does not declare"]),
    ("the root's, by its name", BESIDE, ["shelf"], ["shelf:docs/a.md"],
     ["the proof shelf:docs/a.md names the root's repository: give it with no prefix"]),
    ("another the card does not name", BESIDE, ["shelf"], ["lib:a.md"],
     ["the proof lib:a.md is in a repository that `repos` does not name (lib)"]),
    ("the root's, which the card does not name", BESIDE, ["lib"], ["docs/a.md", "docs/b.md"],
     ["the proof docs/a.md is in a repository that `repos` does not name (shelf)",
      "the proof docs/b.md is in a repository that `repos` does not name (shelf)"]),
    ("the root's, not declared", {"lib": "../lib"}, ["lib"], ["docs/a.md", "docs/b.md", "lib:a.md"], [None]),
    ("inside another's folder", SUB, ["shelf"], ["sub/x.md"], ["sub:x.md"]),
    ("inside another's folder, written loosely", SUB, ["shelf"], ["./sub//x.md"], ["sub:x.md"]),
    ("inside another's folder, by the root's name", SUB, ["shelf"], ["shelf:sub/x.md"], ["sub:x.md"]),
    ("inside another's folder, with no root's declared", {"sub": "sub"}, ["sub"], ["sub/x.md"], ["sub:x.md"]),
    ("inside a folder inside another that is not the root's", DEEP, ["shelf", "lib"], ["lib:deep/x.md"], ["deep:x.md"]),
    ("inside the deepest of three", DEEP, ["shelf", "one"], ["a/b/c/x.md", "one:b/c/x.md", "one:b/x.md"],
     ["three:x.md", "three:x.md", "two:x.md"]),
    ("inside one beside the root, from the one around both", UP, ["shelf", "up"], ["up:lib/x.md"], ["lib:x.md"]),
    ("inside a folder of two names, by the one the card names", {**SUB, "a": "sub", "z": "sub"}, ["shelf", "a"],
     ["sub/x.md"], ["a:x.md"]),
    ("in a folder whose name only starts so", SUB, ["shelf"], ["subway/x.md", "sub", "docs/sub/x.md"], []),
    ("in a folder of two names", {**SUB, "a": "sub"}, ["shelf", "a", "sub"], ["a:x.md", "sub:x.md"], []),
    # The data does not say the name of the root's folder: the git around it, or a closing, says that the file is not its.
    ("the root's, from the one around it", UP, ["shelf", "up"], ["up:shelf/docs/a.md"], []),
]


@pytest.mark.parametrize("repos, own, proofs, lines", [case[1:] for case in CARDS], ids=[case[0] for case in CARDS])
def test_a_card_names_the_repository_of_each_proof(project, capsys, repos, own, proofs, lines):
    """Each proof has one finding at most, whether its step is ticked or not, and a card with no root's repository one for
    all. A text of one word is the form a proof takes."""
    declare(project, repos)
    for name in ("B1", "B2"):
        path = project / "cards" / f"{name}.toml"
        given = path.read_text(encoding="utf-8")
        path.write_text(given.replace('repos = ["shelf"]', f'repos = ["{next(iter(repos), "shelf")}"]'), encoding="utf-8")
    carded(project, own, *(([proof], []) for proof in proofs))
    assert ask(project, capsys, "render")[0] == 0
    at = "cards/B3.toml"
    said = [say(f) for f in ops.check(project)[1] if f.file == at]
    if lines == [None]:
        expected = [f"{at}: gives a proof with no repository, and no `[[repo]]` of `notch.toml` has the path `.`: "
                    "declare the root's"]
    else:
        expected = [f"{at}: step {n}: " + (line if " " in line else
                                           f"the proof {proof} is in the folder of another repository: write it {line}")
                    for n, (proof, line) in enumerate(zip(proofs, lines), 1)]
    assert said == expected
    if lines and lines != [None] and " " not in lines[0]:
        carded(project, sorted({*own, *(line.split(":")[0] for line in lines)}), *(([line], []) for line in lines))
        assert ask(project, capsys, "render")[0] == 0 and [f for f in ops.check(project)[1] if f.file == at] == []


def test_a_closed_card_keeps_the_repository_it_closed_with(project, capsys):
    """A folder of the root's repository that becomes one of its own, and is declared, changes no card closed before it;
    an open card is asked to name it."""
    declare(project, {"shelf": ".", "pipeline": "ci", "code": "src"})
    assert ask(project, capsys, "render")[0] == 0
    said = [(f.code, f.file, f.params["form"]) for f in ops.check(project)[1]]
    assert said == [("proof-repo-inner", f"cards/{name}.toml", f"code:{path}") for name, path in (
        ("B2", "books/model.py"), ("B2", "books/api.py"), ("B2", "books/api.py"), ("B2", "books/test_api.py"),
        ("B3", "readers/model.py"), ("B3", "readers/test_model.py"))]


def test_a_closed_card_still_names_the_repository_of_each_proof(project, capsys):
    """Its folders may change under it, its data may not: a proof written again in a repository that `repos` does not name
    is a finding, and is not closed again."""
    declare(project, BESIDE)
    committed(project.parent / "lib", {"src/api.py": API})
    put(project, "src/api.py", API)
    ticked(project, capsys, ["shelf"], (["src/api.py"], ["def listed"]))
    assert close(project, capsys, f"shelf@{committed(project)}")[0] == 0 and ops.check(project)[1] == []
    swap(project, "cards/B3.toml", 'proof = ["src/api.py"]', 'proof = ["lib:src/api.py"]')
    assert "proof-repo-not-named" in [f.code for f in ops.check(project)[1]]
    kept = written(project)
    code, out = close(project, capsys, again=True)
    assert code == 2 and "that `repos` does not name" in out and written(project) == kept, out
