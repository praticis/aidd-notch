"""The code-shape command exercised on tracked files in disposable repositories."""
import os
import subprocess
import sys
import tomllib
import venv
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
GATE = ROOT / "tools" / "check_code_shape.py"


def git(root, *args):
    return subprocess.run(["git", "-C", str(root), *args], check=True, capture_output=True, text=True)


@pytest.fixture
def project(tmp_path):
    git(tmp_path, "init", "-q")
    for folder in ("src", "tests", "tools", "examples"):
        (tmp_path / folder).mkdir()
    (tmp_path / "notch").write_text("# launcher\n", encoding="utf-8")
    git(tmp_path, "add", "notch")
    return tmp_path


def plant(root, name, content):
    path = root / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(content)
    git(root, "add", name)
    return path


def gate(root, python=sys.executable, env=None):
    return subprocess.run([str(python), str(GATE)], cwd=root, capture_output=True, text=True, env=env)


def function(decisions):
    return ("def candidate(value):\n" + "".join("    if value:\n        value -= 1\n" for _ in range(decisions))
            + "    return value\n").encode()


@pytest.mark.parametrize("name", ["src/sample.py", "notch"])
def test_C901_accepts_nine_and_rejects_ten_including_launcher(project, name):
    plant(project, name, function(8))
    result = gate(project)
    assert result.returncode == 0, result.stderr + result.stdout
    plant(project, name, function(9))
    result = gate(project)
    assert result.returncode != 0
    assert "C901" in result.stdout + result.stderr and name in result.stdout + result.stderr


@pytest.mark.parametrize("name", ["src/space name.py", "tests/file.py", "tools/file.py", "notch"])
def test_370_lines_pass_and_371_fail_for_each_scope(project, name):
    plant(project, name, b"# line\n" * 370)
    result = gate(project)
    assert result.returncode == 0, result.stderr + result.stdout
    plant(project, name, b"# line\n" * 371)
    result = gate(project)
    assert result.returncode != 0
    output = result.stdout + result.stderr
    assert name in output and "371" in output


@pytest.mark.parametrize("content", [b"", b"# line\n" * 370, b"# line\n" * 369 + b"# last",
                                    b"# line\r\n" * 370])
def test_line_endings_and_empty_files_at_the_limit(project, content):
    plant(project, "src/lines.py", content)
    result = gate(project)
    assert result.returncode == 0, result.stdout + result.stderr


def test_last_unterminated_line_counts(project):
    plant(project, "src/lines.py", b"# line\n" * 370 + b"# last")
    result = gate(project)
    assert result.returncode != 0
    assert "src/lines.py" in result.stdout + result.stderr and "371" in result.stdout + result.stderr


def test_examples_are_outside_both_rules(project):
    plant(project, "examples/large.py", function(9) + b"# line\n" * 371)
    result = gate(project)
    assert result.returncode == 0, result.stdout + result.stderr


def test_command_from_subdirectory_checks_repository_root(project):
    plant(project, "src/bad.py", b"# line\n" * 371)
    result = gate(project / "tests")
    assert result.returncode != 0
    assert "src/bad.py" in result.stdout + result.stderr and "371" in result.stdout + result.stderr


def test_missing_tracked_file_is_an_error(project):
    plant(project, "src/missing.py", b"# line\n").unlink()
    result = gate(project)
    assert result.returncode != 0 and "src/missing.py" in result.stdout + result.stderr


def test_missing_git_is_an_error(project, tmp_path):
    env = os.environ.copy()
    env["PATH"] = str(tmp_path / "empty-path")
    result = gate(project, env=env)
    assert result.returncode != 0 and "git" in (result.stdout + result.stderr).lower()


def test_missing_ruff_is_an_error(project, tmp_path):
    env = tmp_path / "venv"
    venv.create(env, with_pip=False)
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    result = gate(project, python=python)
    assert result.returncode != 0 and "ruff" in (result.stdout + result.stderr).lower()


def test_ci_runs_gate():
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "run: python tools/check_code_shape.py" in workflow


def test_test_extra_pins_the_installed_ruff():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "ruff==0.17.6" in project["project"]["optional-dependencies"]["test"]
    version = subprocess.run([sys.executable, "-m", "ruff", "--version"], capture_output=True, text=True, check=True)
    assert version.stdout.strip() == "ruff 0.17.6"
