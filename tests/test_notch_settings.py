"""The launcher `notch` with what a project may set: here, the `check` it runs in a container when `cmarkgfm` is not
installed, which takes the options it is given and writes only what `check` writes."""
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

import aidd_notch
from conftest import EXAMPLE

CHECKOUT = EXAMPLE.parents[1]
# A `docker` that writes down what it is given, and runs the container's script in the folder it would mount at /w.
DOCKER = """#!/bin/sh
printf '%s\\n' "$@" > "$DOCKER_LOG"
if [ -n "$DOCKER_EXIT" ]; then exit "$DOCKER_EXIT"; fi
for arg; do case "$arg" in *:/w:ro) dir="${arg%:/w:ro}";; esac; script="$arg"; done
cd "$dir" && exec sh -c "$script"
"""
# A `pip` that installs nothing and says something, as pip does; it fails when told to.
PIP = "#!/bin/sh\necho 'Collecting what pip says'\nexit ${PIP_EXIT:-0}\n"


def launcher(tmp_path):
    """A copy of the example with this checkout's launcher and the package it runs, and a `bin` of fakes before the
    real Python."""
    root = shutil.copytree(EXAMPLE, tmp_path / "shelf")
    shutil.copy(CHECKOUT / "notch", root / "notch")
    shutil.copy(CHECKOUT / "pyproject.toml", root / "pyproject.toml")
    shutil.copytree(Path(aidd_notch.__file__).parent, root / "src" / "aidd_notch")
    fakes = tmp_path / "bin"
    fakes.mkdir()
    for name, text in (("docker", DOCKER), ("pip", PIP)):
        (fakes / name).write_text(text, encoding="utf-8")
        (fakes / name).chmod(0o755)
    env = {**os.environ, "PATH": f"{fakes}{os.pathsep}{Path(sys.executable).parent}{os.pathsep}{os.environ['PATH']}",
           "DOCKER_LOG": str(tmp_path / "docker.log")}
    return root, env


def test_check_in_a_container_keeps_its_options(tmp_path):
    """Under `python -S` the launcher finds no `cmarkgfm`, and runs `check` in a container: with `--json`, its stdout
    is the JSON and nothing else, and the option reaches the container's command."""
    root, env = launcher(tmp_path)

    def run(**more):
        return subprocess.run([sys.executable, "-S", str(root / "notch"), "check", "--json"], env={**env, **more},
                              capture_output=True, text=True)
    done = run()
    assert done.returncode == 0, done.stdout + done.stderr
    assert json.loads(done.stdout)["format"] == 1, done.stdout
    script = (tmp_path / "docker.log").read_text(encoding="utf-8").splitlines()[-1]
    assert script.endswith("python -m aidd_notch check --json"), script
    # A container that does not run is a refusal with its reason; one that dies, the unexpected.
    for more, code in (({"PIP_EXIT": "1"}, 2), ({"DOCKER_EXIT": "125"}, 2), ({"DOCKER_EXIT": "126"}, 2),
                       ({"DOCKER_EXIT": "127"}, 2), ({"DOCKER_EXIT": "137"}, 3), ({"PATH": str(tmp_path / "none")}, 2)):
        done = run(**more)
        assert done.returncode == code and done.stdout == "" and "\nnotch: " in f"\n{done.stderr}", (more, done)
