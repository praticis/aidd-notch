"""The calibration's verifier holds what the measure depends on, and nothing else."""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
TOOL = "tools/calibrate_renderer.py"
COMPARED = ["src/aidd_notch/render.py", "tests/render_rss.py", "tests/test_render_memory.py",
            "tests/fixtures/renderer-build.md"]
RECORDED = sorted([*COMPARED, "pyproject.toml", TOOL])
EVIDENCE = ["tests/evidence/renderer-memory.json", "tests/evidence/renderer-memory.md"]
PIN = "pyproject.toml must pin cmarkgfm once in [project] dependencies"
LIMIT = 8 * 1024 * 1024


@pytest.fixture
def copy(tmp_path):
    """The files the tool reads, outside any git repository."""
    for name in [*RECORDED, *EVIDENCE]:
        (tmp_path / name).parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(ROOT / name, tmp_path / name)
    return tmp_path


def verify(root, env=None):
    return subprocess.run([sys.executable, "-I", str(root / TOOL), "--verify", str(root / "tests/evidence")],
                          capture_output=True, text=True, env=env)


def edit(root, name, old, new):
    path = root / name
    text = path.read_text(encoding="utf-8")
    assert text.count(old) == 1, (name, old)
    path.write_text(text.replace(old, new), encoding="utf-8")


def record(root, change):
    path = root / EVIDENCE[0]
    data = json.loads(path.read_text(encoding="utf-8"))
    change(data)
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n", encoding="utf-8")


def test_an_intact_copy_verifies(copy):
    result = verify(copy)
    assert result.returncode == 0, result.stderr
    assert re.fullmatch(r"[0-9a-f]{64}  renderer-memory\.json\n[0-9a-f]{64}  renderer-memory\.md\n", result.stdout)


def test_this_tree_verifies():
    result = verify(ROOT)
    assert result.returncode == 0, result.stderr


DEPS = 'dependencies = ["cmarkgfm==2025.10.22"]'
TEST = 'test = ["pytest>=8", "ruff==0.17.6"]'
OUTSIDE = {
    "description": ('description = "', 'description = "Another '),
    "ruff": ("ruff==0.17.6", "ruff==0.17.7"),
    "script": ('aidd-notch = "aidd_notch.cli:entry"', 'aidd-notch = "aidd_notch.cli:entry"\nother = "a.b:c"'),
    "comment": ("[project]\n", "# a comment\n[project]\n"),
    "before": (DEPS, 'dependencies = ["attrs>=20", "cmarkgfm==2025.10.22"]'),
    "beside": (DEPS, 'dependencies = ["cmarkgfm==2025.10.22", "cmarkgfm-extras>=1"]'),
    "spelled": (DEPS, 'dependencies = ["CMarkGFM == 2025.10.22"]'),
    "spaced": (DEPS, 'dependencies = [" cmarkgfm\\t== 2025.10.22 "]'),
    "build": ("requires = [", 'requires = ["cmarkgfm", '),
    "extra": (TEST, 'test = ["pytest>=8", "ruff==0.17.6", "cmarkgfm>=2020"]'),
}


@pytest.mark.parametrize("case", OUTSIDE)
def test_pyproject_outside_the_pin_verifies(copy, case):
    edit(copy, "pyproject.toml", *OUTSIDE[case])
    result = verify(copy)
    assert result.returncode == 0, result.stderr


NOT_ONE = {
    "empty": (DEPS, "dependencies = []"),
    "other": (DEPS, 'dependencies = ["attrs"]'),
    "extras-only": (DEPS, 'dependencies = ["cmarkgfm-extras==1"]'),
    "twice": (DEPS, 'dependencies = ["cmarkgfm==2025.10.22", "cmarkgfm==2025.10.22"]'),
    "twice-cased": (DEPS, 'dependencies = ["cmarkgfm==2025.10.22", "CMARKGFM==2025.10.22"]'),
    "twice-spaced": (DEPS, 'dependencies = ["cmarkgfm==2025.10.22", " cmarkgfm>=2020"]'),
    "url-spaced": (DEPS, 'dependencies = ["cmarkgfm==2025.10.22", " cmarkgfm @ https://example.invalid/cmarkgfm.whl"]'),
    ">=": (DEPS, 'dependencies = ["cmarkgfm>=2025.10.22"]'),
    "~=": (DEPS, 'dependencies = ["cmarkgfm~=2025.10.22"]'),
    "<=": (DEPS, 'dependencies = ["cmarkgfm<=2025.10.22"]'),
    "==*": (DEPS, 'dependencies = ["cmarkgfm==2025.*"]'),
    "==,<": (DEPS, 'dependencies = ["cmarkgfm==2025.10.22,<2026"]'),
    "===": (DEPS, 'dependencies = ["cmarkgfm===2025.10.22"]'),
    "extra": (DEPS, 'dependencies = ["cmarkgfm[x]==2025.10.22"]'),
    "marker": (DEPS, """dependencies = ["cmarkgfm==2025.10.22; python_version >= '3.11'"]"""),
    "url": (DEPS, 'dependencies = ["cmarkgfm @ https://example.invalid/cmarkgfm.whl"]'),
    "bare": (DEPS, 'dependencies = ["cmarkgfm"]'),
    "newline": (DEPS, 'dependencies = ["cmarkgfm\\n==2025.10.22"]'),
    "project": (None, "project = 1\n"),
    "not-a-list": (DEPS, 'dependencies = "cmarkgfm==2025.10.22"'),
    "not-texts": (DEPS, 'dependencies = [1, "cmarkgfm==2025.10.22"]'),
    "not-toml": (DEPS, "dependencies = [cmarkgfm"),
}


@pytest.mark.parametrize("case", NOT_ONE)
def test_a_pin_that_is_not_one_exact_version_fails(copy, case):
    old, new = NOT_ONE[case]
    if old is None:
        (copy / "pyproject.toml").write_text(new, encoding="utf-8")
    else:
        edit(copy, "pyproject.toml", old, new)
    result = verify(copy)
    assert result.returncode == 1 and PIN in result.stderr, result.stderr


def test_a_pin_only_in_an_extra_fails(copy):
    edit(copy, "pyproject.toml", DEPS, "dependencies = []")
    edit(copy, "pyproject.toml", TEST, 'test = ["pytest>=8", "ruff==0.17.6", "cmarkgfm==2025.10.22"]')
    result = verify(copy)
    assert result.returncode == 1 and PIN in result.stderr, result.stderr


def test_another_pinned_version_fails(copy):
    edit(copy, "pyproject.toml", "cmarkgfm==2025.10.22", "cmarkgfm==2025.10.23")
    result = verify(copy)
    assert result.returncode == 1
    assert "pins cmarkgfm 2025.10.23, and the calibration measured 2025.10.22" in result.stderr, result.stderr


@pytest.mark.parametrize("name", COMPARED)
def test_each_compared_input_is_held(copy, name):
    with (copy / name).open("a", encoding="utf-8") as file:
        file.write("\n")
    result = verify(copy)
    assert result.returncode == 1
    assert "calibration inputs differ from this tree" in result.stderr and name in result.stderr, result.stderr


def test_the_tool_is_not_compared(copy):
    with (copy / TOOL).open("a", encoding="utf-8") as file:
        file.write("# a comment\n")
    result = verify(copy)
    assert result.returncode == 0, result.stderr


def extra_key(data):
    data["inputs"]["README.md"] = "0" * 64


def missing_key(data):
    del data["inputs"][TOOL]


def renamed_key(data):
    data["inputs"]["tools/other.py"] = data["inputs"].pop(TOOL)


def not_an_object(data):
    data["inputs"] = sorted(data["inputs"].items())


@pytest.mark.parametrize("change", [extra_key, missing_key, renamed_key, not_an_object])
def test_the_recorded_inputs_keep_their_shape(copy, change):
    record(copy, change)
    result = verify(copy)
    assert result.returncode == 1 and "the recorded inputs are not" in result.stderr, result.stderr


def bound(data):
    data["bound"] += 1


def installed(data):
    data["installed"]["omit-tree"] = "0" * 64


def condition_more(data):
    data["rss"]["intact/other"] = data["rss"]["intact/page"]


def condition_less(data):
    del data["rss"]["omit-parser/page"]


def same_pids(data):
    for row in data["rss"]["intact/page"]:
        row["pid"] = 1


def sample_repeated(data):
    data["rss"]["intact/page"][1]["sample"] = 1


def row_load(data):
    data["rss"]["omit-tree/page"][0]["load"] = "empty"


def row_hash(data):
    data["rss"]["omit-tree/page"][0]["hash"] = "0" * 64


def row_stderr(data):
    data["rss"]["omit-tree/page"][0]["stderr"] = "something else"


def above_with_exit_0(data):
    row = data["rss"]["intact/page"][0]
    row["bytes"], row["stderr"] = LIMIT + 1, "current RSS growth exceeded bound"


def margin_not_over_spread(data):
    data["rss"]["intact/page"][0]["bytes"] = LIMIT


def margin_equals_spread(data):
    rows = data["rss"]["omit-tree/page"]
    low = min(row["bytes"] for row in rows)
    rows[0]["bytes"] = 2 * low - LIMIT


def observed_at_the_bound(data):
    data["rss"]["omit-parser/page"][0]["bytes"] = LIMIT


def base_19(data):
    data["timings"]["shelf"]["base"].pop()


def current_19(data):
    data["timings"]["shelf"]["current"].pop()


def base_21(data):
    data["timings"]["shelf"]["base"].append(data["timings"]["shelf"]["base"][0])


TAMPERED = {bound: "unexpected RSS bound or renderer hash", installed: "unexpected RSS bound or renderer hash",
            condition_more: "unexpected set of RSS conditions", condition_less: "unexpected set of RSS conditions",
            same_pids: "five distinct readings", sample_repeated: "five distinct readings",
            row_load: "workload or renderer hash mismatch", row_hash: "workload or renderer hash mismatch",
            row_stderr: "unexpected child result", above_with_exit_0: "unexpected child result",
            margin_not_over_spread: "RSS margin", margin_equals_spread: "RSS margin",
            observed_at_the_bound: "report differs from the recorded data", base_19: "expected 20 pairs",
            current_19: "expected 20 pairs", base_21: "expected 20 pairs"}


@pytest.mark.parametrize("change", TAMPERED)
def test_a_tampered_record_fails(copy, change):
    record(copy, change)
    result = verify(copy)
    assert result.returncode == 1 and TAMPERED[change] in result.stderr, result.stderr


def test_a_longer_report_fails(copy):
    with (copy / EVIDENCE[1]).open("ab") as file:
        file.write(b"\n")
    result = verify(copy)
    assert result.returncode == 1 and "report differs from the recorded data" in result.stderr, result.stderr


def measure(root, out, path):
    return subprocess.run([sys.executable, "-I", str(root / TOOL), str(out)], capture_output=True, text=True,
                          env={"PATH": str(path)})


def test_the_measure_refuses_another_cmarkgfm(copy):
    edit(copy, "pyproject.toml", "cmarkgfm==2025.10.22", "cmarkgfm==2025.10.23")
    out = copy / "out"
    result = measure(copy, out, copy / "no-bin")
    assert result.returncode == 1
    assert "the installed cmarkgfm 2025.10.22 is not the pinned 2025.10.23" in result.stderr, result.stderr
    assert not out.exists()


def test_the_measure_records_the_six_inputs(copy):
    """A git that names a commit and archives nothing stops the measure before it installs anything."""
    fake = copy / "bin/git"
    fake.parent.mkdir()
    fake.write_text('#!/bin/sh\n[ "$3" = rev-parse ] && echo 0000000000000000000000000000000000000000\nexit 0\n')
    fake.chmod(0o755)
    out = copy / "out"
    result = measure(copy, out, fake.parent)
    assert result.returncode == 1 and "base.tar" in result.stderr, result.stderr
    assert sorted(json.loads((out / "renderer-memory.json").read_text(encoding="utf-8"))["inputs"]) == RECORDED


def test_the_verifier_needs_no_git(copy):
    result = verify(copy, env={"PATH": str(copy / "no-bin")})
    assert result.returncode == 0, result.stderr


def test_the_verifier_needs_nothing_installed(copy):
    result = subprocess.run([sys.executable, "-I", "-S", str(copy / TOOL), "--verify", str(copy / "tests/evidence")],
                            capture_output=True, text=True)
    assert result.returncode == 0, result.stderr


def test_ci_verifies_the_calibration_last():
    workflow = (ROOT / ".github/workflows/ci.yml").read_text(encoding="utf-8")
    step = ("      - name: The renderer's calibration verifies offline\n"
            "        run: python tools/calibrate_renderer.py --verify tests/evidence\n")
    assert workflow.endswith(step)
    assert re.findall(r"(?m)^\s*(?:-\s*)?(?:if|continue-on-error)\s*:.*", workflow) == ["    if: ${{ always() }}"]
