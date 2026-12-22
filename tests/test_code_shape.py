"""The code-shape command exercised on tracked files in disposable repositories."""
import os
import re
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


@pytest.mark.parametrize("name", ["src/sample.py", "tests/sample.py", "tools/sample.py", "notch"])
def test_C901_accepts_nine_and_rejects_ten_including_launcher(project, name):
    plant(project, name, function(8))
    result = gate(project)
    assert result.returncode == 0, result.stderr + result.stdout
    plant(project, name, function(9))
    result = gate(project)
    assert result.returncode != 0
    assert "C901" in result.stdout + result.stderr and name in result.stdout + result.stderr


@pytest.mark.parametrize("name", ["src/space name.py", "src/café.py", "tests/file.py", "tools/file.py", "notch"])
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


def test_non_python_data_are_not_counted(project):
    plant(project, "src/data.txt", b"line\n" * 371)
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


def test_untracked_launcher_is_an_error(project):
    git(project, "rm", "--cached", "notch")
    result = gate(project)
    assert result.returncode != 0 and "notch" in result.stdout + result.stderr


def test_tracked_symlink_is_an_error(project):
    target = project / "examples" / "target.py"
    target.write_text("# target\n", encoding="utf-8")
    link = project / "src" / "link.py"
    try:
        link.symlink_to(target)
    except OSError:
        pytest.skip("creating symbolic links is unavailable")
    git(project, "add", "src/link.py")
    result = gate(project)
    assert result.returncode != 0 and "src/link.py" in result.stdout + result.stderr


def test_missing_git_is_an_error(project, tmp_path):
    env = os.environ.copy()
    env["PATH"] = str(tmp_path / "empty-path")
    result = gate(project, env=env)
    assert result.returncode != 0 and "git" in (result.stdout + result.stderr).lower()
    assert "Traceback" not in result.stderr


def test_outside_a_git_repository_is_an_error(tmp_path):
    result = gate(tmp_path)
    assert result.returncode != 0 and "git" in (result.stdout + result.stderr).lower()
    assert "Traceback" not in result.stderr


def test_missing_ruff_is_an_error(project, tmp_path):
    env = tmp_path / "venv"
    venv.create(env, with_pip=False)
    python = env / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    result = gate(project, python=python)
    assert result.returncode != 0 and "No module named ruff" in result.stderr
    assert "Traceback" not in result.stderr


def test_ci_runs_gate():
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    assert "      - name: Check code shape\n        run: python tools/check_code_shape.py\n" in workflow
    assert re.findall(r"(?m)^\s*(?:-\s*)?(?:if|continue-on-error)\s*:.*", workflow) == ["    if: ${{ always() }}"]


def test_test_extra_pins_the_installed_ruff():
    project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8"))
    assert "ruff==0.17.6" in project["project"]["optional-dependencies"]["test"]
    version = subprocess.run([sys.executable, "-m", "ruff", "--version"], capture_output=True, text=True, check=True)
    assert version.stdout.strip() == "ruff 0.17.6"


@pytest.mark.parametrize("folder", ["build", ".venv"])
def test_ruff_checks_tracked_files_in_ignored_directories(project, folder):
    (project / ".gitignore").write_text("build/\n", encoding="utf-8")
    path = project / "src" / folder / "complex.py"
    path.parent.mkdir()
    path.write_bytes(function(9))
    git(project, "add", "-f", str(path.relative_to(project)))
    result = gate(project)
    assert result.returncode != 0
    assert "C901" in result.stdout + result.stderr and "complex.py" in result.stdout + result.stderr


def test_ruff_does_not_honor_noqa_for_complexity(project):
    content = function(9).replace(b"def candidate(value):", b"def candidate(value):  # noqa: C901")
    plant(project, "src/noqa.py", content)
    result = gate(project)
    assert result.returncode != 0 and "C901" in result.stdout + result.stderr


@pytest.mark.parametrize(("filename", "heading"), [
    ("ruff.toml", "[lint.per-file-ignores]"),
    ("pyproject.toml", "[tool.ruff.lint.per-file-ignores]"),
])
def test_ruff_ignores_nested_per_file_configuration(project, filename, heading):
    plant(project, "src/nested/complex.py", function(9))
    (project / "src" / "nested" / filename).write_text(heading + '\n"*" = ["C901"]\n', encoding="utf-8")
    result = gate(project)
    assert result.returncode != 0 and "C901" in result.stdout + result.stderr


def test_ruff_receives_only_the_tracked_files_after_separator(project, monkeypatch):
    import runpy
    from types import SimpleNamespace

    plant(project, "src/code.py", b"# code\n")
    monkeypatch.chdir(project)
    real_run = subprocess.run
    calls = []

    def observe(command, **kwargs):
        if command[1:3] == ["-m", "ruff"]:
            calls.append(command)
            return SimpleNamespace(returncode=0, stderr=b"")
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", observe)
    assert runpy.run_path(str(GATE))["main"]() == 0
    assert len(calls) == 1
    position = calls[0].index("--")
    assert set(calls[0][position + 1:]) == {"notch", "src/code.py"}


def test_empty_tracked_scope_does_not_run_ruff(project, monkeypatch, capsys):
    import runpy
    from types import SimpleNamespace

    git(project, "rm", "--cached", "notch")
    monkeypatch.chdir(project)
    real_run = subprocess.run
    calls = []

    def observe(command, **kwargs):
        if command[1:3] == ["-m", "ruff"]:
            calls.append(command)
            return SimpleNamespace(returncode=0, stderr=b"")
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", observe)
    assert runpy.run_path(str(GATE))["main"]() == 2
    assert not calls
    assert "notch" in capsys.readouterr().err


@pytest.mark.skipif(os.name == "nt", reason="Windows does not allow LF in a filename")
def test_repository_name_ending_in_lf_is_not_confused_with_sibling(tmp_path):
    normal = tmp_path / "repo"
    newline = tmp_path / "repo\n"
    for root in (normal, newline):
        root.mkdir()
        git(root, "init", "-q")
        for folder in ("src", "tests", "tools"):
            (root / folder).mkdir()
        plant(root, "notch", b"# launcher\n")
    plant(newline, "src/bad.py", b"# line\n" * 371)
    result = gate(newline)
    assert result.returncode != 0
    assert "src/bad.py" in result.stdout + result.stderr and "371" in result.stdout + result.stderr


@pytest.mark.parametrize("change", ["job-if", "step-if", "continue", "renamed"])
def test_ci_guard_rejects_disabled_or_changed_gate(monkeypatch, change):
    workflow = ROOT / ".github/workflows/ci.yml"
    original = workflow.read_text(encoding="utf-8")
    step = "      - name: Check code shape\n"
    assert original.count(step) == 1
    changes = {
        "job-if": original.replace("    runs-on: ubuntu-latest\n", "    runs-on: ubuntu-latest\n    if: false\n"),
        "step-if": original.replace(step, step + "        if: false\n"),
        "continue": original.replace(step, step + "        continue-on-error: true\n"),
        "renamed": original.replace(step, "      - name: Other check\n"),
    }
    read_text = Path.read_text

    def read(path, *args, **kwargs):
        return changes[change] if path == workflow else read_text(path, *args, **kwargs)

    monkeypatch.setattr(Path, "read_text", read)
    with pytest.raises(AssertionError):
        test_ci_runs_gate()


def test_gate_does_not_write_a_ruff_cache(project):
    result = gate(project)
    assert result.returncode == 0, result.stdout + result.stderr
    assert not (project / ".ruff_cache").exists()


@pytest.mark.skipif(os.name == "nt", reason="byte names require a POSIX filesystem")
def test_non_utf8_tracked_name_is_checked(project):
    name = os.fsdecode(b"src/raw\xff.py")
    try:
        plant(project, name, b"# valid\n")
    except OSError:
        pytest.skip("this filesystem does not accept non-UTF-8 names")
    result = gate(project)
    assert result.returncode == 0, result.stdout + result.stderr
    plant(project, name, function(9))
    result = gate(project)
    assert result.returncode != 0 and "C901" in result.stdout + result.stderr


def test_argument_limit_refuses_with_the_system_cause(project, monkeypatch, capsys):
    import errno
    import runpy

    monkeypatch.chdir(project)
    real_run = subprocess.run
    calls = []

    def oversized(command, **kwargs):
        if command[1:3] == ["-m", "ruff"]:
            calls.append(command)
            raise OSError(errno.E2BIG, os.strerror(errno.E2BIG))
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", oversized)
    assert runpy.run_path(str(GATE))["main"]() == 2
    assert len(calls) == 1
    assert os.strerror(errno.E2BIG) in capsys.readouterr().err


@pytest.mark.parametrize(("encoding", "byte"), [("latin-1", b"\xe9"), ("cp1252", b"\x80")])
def test_unreadable_python_encoding_is_refused(project, encoding, byte):
    source = b"# coding: " + encoding.encode() + b"\n# " + byte + b"\n" + function(9)
    compile(source, "src/encoded.py", "exec")
    plant(project, "src/encoded.py", source)
    result = gate(project)
    assert result.returncode == 2
    assert "src/encoded.py" in result.stderr


def test_utf8_complexity_control_is_reported(project):
    plant(project, "src/encoded.py", "# café\n".encode() + function(9))
    result = gate(project)
    assert result.returncode == 1 and "C901" in result.stdout + result.stderr


def test_any_ruff_stderr_causes_refusal(project, monkeypatch, capsys):
    import runpy
    from types import SimpleNamespace

    monkeypatch.chdir(project)
    real_run = subprocess.run
    calls = []

    def noisy(command, **kwargs):
        if command[1:3] == ["-m", "ruff"]:
            calls.append(command)
            return SimpleNamespace(returncode=0, stderr=b"unreadable source\n")
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", noisy)
    assert runpy.run_path(str(GATE))["main"]() == 2
    assert len(calls) == 1
    assert "unreadable source" in capsys.readouterr().err


def test_corrupt_git_index_reports_git_cause(project, monkeypatch):
    monkeypatch.setenv("LC_ALL", "C")
    (project / ".git" / "index").write_bytes(b"x")
    result = gate(project)
    assert result.returncode == 2
    assert "index file smaller than expected" in result.stderr
    assert "Traceback" not in result.stderr
