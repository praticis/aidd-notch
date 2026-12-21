"""Nothing read outside the project's root: a path a card gives is one of the project, and no file or folder is read or
listed where it resolves outside the root or into `.git`, nor anything of it shown; a link that stays in the root reads
as before."""

import json

import pytest
from conftest import ask


def proving(project, path, term="class Book"):
    card = project / "cards" / "B2.toml"
    text = card.read_text(encoding="utf-8")
    old = 'proof = ["src/books/model.py"]\nproof_has = ["class Book"]'
    assert text.count(old) == 1
    card.write_text(text.replace(old, f'proof = ["{path}"]\nproof_has = ["{term}"]'), encoding="utf-8")


def found(project, capsys):
    code, out = ask(project, capsys, "check", "--json")
    assert code in (0, 1), out
    return json.loads(out)["findings"]


@pytest.mark.parametrize("path", ["/etc/hostname", "../x", "a/../../x", "a/..", "..", ".git/config", "a/.git/b",
                                  ".GIT/config", ".git./config"])
def test_a_path_out_of_the_project_is_out_of_form(project, capsys, path):
    proving(project, path)
    assert any(f["code"] == "out-of-form" and f["params"]["text"] == path for f in found(project, capsys))


@pytest.mark.parametrize("path", ["./src/books/model.py", "src//books/model.py", "a..b", ".github/x", ".gitignore"])
def test_a_path_of_the_project_keeps_its_form(project, capsys, path):
    proving(project, path)
    assert not any(f["code"] == "out-of-form" for f in found(project, capsys))
