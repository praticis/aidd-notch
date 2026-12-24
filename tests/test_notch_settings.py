"""The launcher `notch` with what a project may set: here, the `check` it runs in a container when `cmarkgfm` is not
installed, which takes the options it is given and writes only what `check` writes."""
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import aidd_notch
import pytest
from conftest import EXAMPLE, LAUNCHED, git, notch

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


def test_check_in_a_container_quotes_each_option(tmp_path):
    """Each option reaches the container's command as one word, whatever it holds: none runs as a command of its own."""
    root, env = launcher(tmp_path)
    planted = tmp_path / "planted"
    option = f"--json; touch {planted}"
    done = subprocess.run([sys.executable, "-S", str(root / "notch"), "check", option], env=env, capture_output=True,
                          text=True)
    script = (tmp_path / "docker.log").read_text(encoding="utf-8").splitlines()[-1]
    assert script.endswith(f"python -m aidd_notch check {shlex.quote(option)}"), script
    assert done.returncode == 2 and not planted.exists(), done


@pytest.mark.parametrize("target, why", [("../out.toml", "it resolves outside the project's root"),
                                         (None, "No such file or directory")], ids=["outside", "missing"])
def test_check_in_a_container_reads_no_version_outside_the_root(tmp_path, target, why):
    """The version of the renderer is what `pyproject.toml` pins: one by a link out of the root is not read, and nothing
    of it is said, nor is any container run."""
    root, env = launcher(tmp_path)
    (tmp_path / "out.toml").write_text('[project]\ndependencies = ["cmarkgfm==0; echo CANARY"]\n', encoding="utf-8")
    (root / "pyproject.toml").unlink()
    if target:
        (root / "pyproject.toml").symlink_to(target)
    done = subprocess.run([sys.executable, "-S", str(root / "notch"), "check"], env=env, capture_output=True, text=True)
    assert done.returncode == 2 and done.stderr == f"notch: pyproject.toml cannot be read ({why})\n", done
    assert not (tmp_path / "docker.log").exists()


def test_the_launcher_refuses_other_paths(repo):
    """The launcher reads the folders by today's names on `close`'s route that reads them, and refuses there a
    `notch.toml` that gives other ones, that is no TOML, or that is there and does not read, before it reads a card;
    with `--again`, `--commit` or on `step` it goes to the package as it is, which reads the folders given."""
    alone = notch(repo, "close", "B2")
    moved = [f'[paths]\n{folder} = "elsewhere"\n' for folder in ("roadmap", "cards", "state", "pages")]
    for text in (*moved, "not TOML [\n", f"deep = {'[' * 9999}{']' * 9999}\n"):
        (repo / "notch.toml").write_text(text, encoding="utf-8")
        done = notch(repo, "close", "B2")
        assert done.returncode == 2 and "notch.toml" in done.stderr and not (repo / "state" / "B2.toml.partial").exists()
    settings = repo / "notch.toml"
    unread = [lambda: settings.symlink_to("shared/notch.toml"), settings.mkdir]
    unread += [lambda: (settings.write_text("", encoding="utf-8"), settings.chmod(0))] if os.geteuid() else []
    for make in [*unread, None]:
        if settings.is_dir() and not settings.is_symlink():
            settings.rmdir()
        else:
            settings.unlink()
        if make is None:
            break
        make()
        done = notch(repo, "close", "B2")
        assert done.returncode == 2 and "notch.toml cannot be read" in done.stderr and "Traceback" not in done.stderr, done
    for text in ('[paths]\ncards = "cards"\n', ""):
        (repo / "notch.toml").write_text(text, encoding="utf-8")
        git(repo, "add", "notch.toml")
        git(repo, "commit", "-q", "-m", "settings")
        assert notch(repo, "close", "B2").stderr == alone.stderr
    (repo / "notch.toml").write_text('[paths]\ncards = "fichas"\n', encoding="utf-8")
    for args in (("close", "B1", "--again"), ("close", "B2", "--commit", "shelf@1234567"), ("step", "B2", "3")):
        assert "notch.toml" not in notch(repo, *args).stderr, args


def test_a_failure_no_one_foresaw_in_the_launcher_exits_3(repo, tmp_path):
    """What the launcher does before the tool, as judging a card in git or asking git, exits 3 when it fails in a way no
    one foresaw, as the tool does: 1 would say a finding."""
    (repo / "cards" / "Z1.toml").write_text("step = 3\n", encoding="utf-8")
    git(repo, "add", "-A")
    git(repo, "commit", "-q", "-m", "a card whose steps are a number")
    (tmp_path / "no-git").mkdir()
    for env in ({}, {"PATH": str(tmp_path / "no-git")}):
        done = subprocess.run([sys.executable, str(repo / "notch"), "close", "Z1"], env={**LAUNCHED, **env},
                              capture_output=True, text=True)
        assert done.returncode == 3 and "Traceback" in done.stderr and "unexpected failure" in done.stderr, done
