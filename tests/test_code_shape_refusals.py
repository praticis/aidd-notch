"""Tests that distinguish the gate's own refusal from Ruff's result."""
import runpy
import subprocess
from types import SimpleNamespace

import pytest

from test_code_shape import GATE, plant, project


def test_utf8_validation_refuses_before_running_ruff(project, monkeypatch, capsys):
    plant(project, "src/invalid.py", b"# coding: latin-1\n# \xe9\n")
    monkeypatch.chdir(project)
    real_run = subprocess.run
    calls = []

    def silent_ruff(command, **kwargs):
        if command[1:3] == ["-m", "ruff"]:
            calls.append(command)
            return SimpleNamespace(returncode=0, stderr=b"")
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", silent_ruff)
    assert runpy.run_path(str(GATE))["main"]() == 2
    assert not calls
    message = capsys.readouterr().err
    assert "src/invalid.py" in message and "UTF-8" in message


@pytest.mark.parametrize("exit_code", [0, 1, 2])
def test_ruff_stderr_is_refused_for_every_exit_code(project, monkeypatch, capsysbinary, exit_code):
    monkeypatch.chdir(project)
    real_run = subprocess.run
    message = b"arbitrary \x00\xff output\n"

    def noisy_ruff(command, **kwargs):
        if command[1:3] == ["-m", "ruff"]:
            return SimpleNamespace(returncode=exit_code, stderr=message)
        return real_run(command, **kwargs)

    monkeypatch.setattr(subprocess, "run", noisy_ruff)
    assert runpy.run_path(str(GATE))["main"]() == 2
    assert capsysbinary.readouterr().err == message
