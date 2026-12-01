"""What the tests share: a copy of the example project for each case, so the example itself is never touched, and the
command line run on it."""
import shutil
from pathlib import Path

import pytest

from aidd_notch import cli

EXAMPLE = Path(__file__).resolve().parents[1] / "examples" / "shelf"


@pytest.fixture
def project(tmp_path):
    return shutil.copytree(EXAMPLE, tmp_path / "shelf")


def run(root, capsys, *args):
    code = cli.main(["--root", str(root), *args])
    return code, capsys.readouterr().out


def swap(root, rel, old, new):
    path = root / rel
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, (rel, old)
    path.write_text(text.replace(old, new), encoding="utf-8", newline="\n")
