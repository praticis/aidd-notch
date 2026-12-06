"""The RSS probe against known readings, workloads and child process outcomes."""
import hashlib
import json
import os
import runpy
import subprocess
import sys
from pathlib import Path
from unittest.mock import Mock

import pytest
import render_rss
import test_render_memory
from aidd_notch import render

HERE = Path(__file__).parent


@pytest.mark.parametrize(("load", "count"), [("page", 2000), ("empty", 20000)])
def test_readings_bracket_the_warmed_workload(monkeypatch, load, count):
    expected = (HERE / "fixtures/renderer-build.md").read_bytes().decode("utf-8") if load == "page" else ""
    draws = 0
    readings = []

    def draw(text):
        nonlocal draws
        assert text == expected
        draws += 1

    def resident():
        readings.append(draws)
        return 987_000 + 4096 * len(readings)

    monkeypatch.setattr(render, "draw", draw)
    monkeypatch.setattr(render_rss, "resident", resident)
    assert render_rss.growth(load) == 4096
    assert readings == [50, 50 + count]
    assert draws == 50 + count


def test_changed_fixture_is_rejected_before_drawing(monkeypatch, tmp_path):
    page = tmp_path / "page.md"
    page.write_bytes(b"Changed workload\n")
    draw = Mock()
    monkeypatch.setattr(render_rss, "FIXTURE", page)
    monkeypatch.setattr(render, "draw", draw)
    monkeypatch.setattr(render_rss, "resident", lambda: 0)
    with pytest.raises(AssertionError):
        render_rss.growth("page")
    draw.assert_not_called()


def test_resident_reads_current_pages_in_bytes(monkeypatch):
    def read_statm(path):
        assert path == Path("/proc/self/statm")
        return "215 7 3 1 0 4 0\n"

    monkeypatch.setattr(Path, "read_text", read_statm)
    monkeypatch.setattr(os, "sysconf", {"SC_PAGE_SIZE": 16_384}.__getitem__, raising=False)
    assert render_rss.resident() == 7 * 16_384


def test_child_reports_the_measurement_and_enforces_eight_mib(monkeypatch, capsys):
    probe = HERE / "render_rss.py"
    # One 4 KiB page above the bound on the second run.
    resident_pages = iter([10, 2058, 10, 2059])

    def read_statm(path):
        assert path == Path("/proc/self/statm")
        return f"5000 {next(resident_pages)} 0 0 0 0 0"

    monkeypatch.setattr(Path, "read_text", read_statm)
    monkeypatch.setattr(os, "sysconf", {"SC_PAGE_SIZE": 4096}.__getitem__, raising=False)
    monkeypatch.setattr(render, "draw", lambda text: "")
    monkeypatch.setattr(sys, "argv", [str(probe), "page", "2"])
    runpy.run_path(str(probe), run_name="__main__")
    file = Path(render.__file__).resolve()
    assert json.loads(capsys.readouterr().out) == {
        "sample": 2, "pid": os.getpid(), "load": "page", "bytes": 8_388_608,
        "path": str(file), "hash": hashlib.sha256(file.read_bytes()).hexdigest(),
    }
    with pytest.raises(SystemExit, match="current RSS growth exceeded bound"):
        runpy.run_path(str(probe), run_name="__main__")
    assert json.loads(capsys.readouterr().out)["bytes"] == 8_392_704


@pytest.mark.parametrize("load", ["page", "empty"])
def test_parent_runs_requested_load_and_reports_child_failure(monkeypatch, load):
    result = subprocess.CompletedProcess([], 1, stdout="8388609", stderr="current RSS growth exceeded bound")
    run = Mock(return_value=result)
    monkeypatch.setattr(subprocess, "run", run)
    with pytest.raises(AssertionError, match="current RSS growth exceeded bound"):
        test_render_memory.test_renderer_resident_memory_is_bounded(load)
    run.assert_called_once_with([sys.executable, "-I", str(HERE / "render_rss.py"), load],
                                capture_output=True, text=True)
