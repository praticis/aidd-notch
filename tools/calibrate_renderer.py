"""Calibrate the installed renderer on Linux, or verify a downloaded calibration offline."""
import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import statistics
import subprocess
import sys
import tarfile
import tempfile
import time
import tomllib
from importlib.metadata import version
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tests"))
from render_rss import FIXTURE, LIMIT

BASE = "98ba21cdf3cb3ae4e43bd6a12a4efd7c98abba91"
RENDER = "src/aidd_notch/render.py"
# A measurement records the hash of each file it depends on, and of the tool that measured. The verifier holds against
# this tree the renderer, the memory probe, its fixture and the memory test, and pyproject.toml's cmarkgfm pin: the rest
# of that file and the tool change for reasons that do not touch what was measured.
RECORDED = [RENDER, "pyproject.toml", "tests/render_rss.py", "tests/test_render_memory.py",
            str(FIXTURE.relative_to(ROOT)), "tools/calibrate_renderer.py"]
COMPARED = [RENDER, "tests/render_rss.py", "tests/test_render_memory.py", str(FIXTURE.relative_to(ROOT))]
# The spaces and tabs a requirement may have around its parts, as pip reads it.
NAME = re.compile(r"[ \t]*([A-Za-z0-9._-]*)")
PIN = re.compile(r"[ \t]*[A-Za-z0-9._-]+[ \t]*==[ \t]*([0-9][0-9A-Za-z.!+]*)[ \t]*")
MUTATIONS = {"intact": None, "omit-tree": "free_tree(address(root))",
             "omit-html": "free_html(address(buffer))", "omit-parser": "native.cmark_parser_free(parser)"}
# None denotes an observation for which either side of the bound is valid.
EXPECTED = {("intact", "page"): False, ("intact", "empty"): False, ("omit-tree", "page"): True,
            ("omit-html", "page"): True, ("omit-parser", "page"): None, ("omit-parser", "empty"): True}


def digest(file):
    return hashlib.sha256(file.read_bytes()).hexdigest()


def pinned():
    """The one exact cmarkgfm version in [project] dependencies, with its name normalized as pip does.

    An extra is not read: pip intersects its specifiers with this one, so it cannot loosen the pin."""
    shape = "pyproject.toml must pin cmarkgfm once in [project] dependencies, as cmarkgfm==<version>"
    try:
        project = tomllib.loads((ROOT / "pyproject.toml").read_text(encoding="utf-8")).get("project")
    except tomllib.TOMLDecodeError as error:
        raise ValueError(f"{shape}: {error}") from error
    texts = project.get("dependencies", []) if isinstance(project, dict) else None
    if not isinstance(texts, list) or not all(isinstance(text, str) for text in texts):
        raise ValueError(f"{shape}: [project] dependencies is not a list of texts")
    found = [text for text in texts if re.sub(r"[-_.]+", "-", NAME.match(text)[1]).lower() == "cmarkgfm"]
    exact = PIN.fullmatch(found[0]) if len(found) == 1 else None
    if not exact:
        raise ValueError(f"{shape}: {found or 'none'}")
    return exact[1]


def git(*args):
    return subprocess.check_output(["git", "-C", ROOT, *args], text=True).strip()


def variant(content, line):
    if line is None:
        return content
    call = line.encode("ascii")
    if content.count(call) != 1:
        raise ValueError(f"expected one release call: {line}")
    return content.replace(call, b"pass")


def installed(directory, source, line):
    """Each variant gets its own installed wheel. Only the pinned dependencies are shared."""
    tree = directory / "source"
    shutil.copytree(source / "src", tree / "src")
    for name in ("LICENSE", "README.md", "pyproject.toml"):
        shutil.copyfile(source / name, tree / name)
    renderer = tree / RENDER
    renderer.write_bytes(variant(renderer.read_bytes(), line))
    env = directory / "venv"
    subprocess.run([sys.executable, "-m", "venv", "--system-site-packages", env], check=True)
    python = env / "bin/python"
    subprocess.run([python, "-m", "pip", "--disable-pip-version-check", "install", "-q",
                    "--no-cache-dir", "--ignore-installed", "--no-deps", tree], cwd=directory, check=True)
    inspect = ("from pathlib import Path; from aidd_notch import render; "
               "assert render.unready() is None, render.unready(); print(Path(render.__file__).resolve())")
    file = Path(subprocess.check_output([python, "-I", "-c", inspect], cwd=directory, text=True).strip())
    if not file.is_relative_to(env) or digest(file) != digest(renderer):
        raise ValueError(f"wrong installed renderer: {file}")
    return python, digest(file)


def samples(python, load, cwd, sha, rows):
    for sample in range(1, 6):
        child = subprocess.run([python, "-I", ROOT / "tests/render_rss.py", load, str(sample)],
                               cwd=cwd, capture_output=True, text=True)
        row = {"sample": sample, "exit": child.returncode, "stderr": child.stderr.strip(), "stdout": child.stdout}
        rows.append(row)
        try:
            observed = json.loads(child.stdout)
        except ValueError as error:
            raise ValueError(f"{load} sample {sample}: exit {child.returncode}, stderr: {child.stderr.strip()}") from error
        if (observed["sample"], observed["load"], observed["hash"]) != (sample, load, sha):
            raise ValueError(f"{load} sample {sample}: mismatched reading: {observed}")
        if not Path(observed["path"]).is_relative_to(python.parents[1]):
            raise ValueError(f"{load} sample {sample}: wrong installed renderer or reading: {observed}")
        row.update(observed)
        del row["stdout"]


def elapsed(python, project, cwd):
    start = time.perf_counter_ns()
    child = subprocess.run([python, "-I", "-B", "-m", "aidd_notch", "--root", project, "check"],
                           cwd=cwd, check=True, capture_output=True)
    milliseconds = (time.perf_counter_ns() - start) / 1_000_000
    if b"No finding." not in child.stdout:
        raise ValueError(f"check failed on {project}")
    return child.stdout, milliseconds


def measure_time(base, current, project, cwd):
    reference = elapsed(base, project, cwd)[0]
    runs = {"base": [], "current": []}
    for i in range(22):
        pair = [("base", base), ("current", current)]
        if i % 2:
            pair.reverse()
        for name, python in pair:
            output, ms = elapsed(python, project, cwd)
            if reference != output:
                raise ValueError(f"check output differs for {project}")
            if i >= 2:
                runs[name].append(ms)
    return runs


def metadata():
    return {"commit": git("rev-parse", "HEAD"), "head": os.environ.get("PR_HEAD_SHA"),
            "run": os.environ.get("GITHUB_RUN_ID"), "attempt": os.environ.get("GITHUB_RUN_ATTEMPT"),
            "runner": platform.platform(), "python": platform.python_version(), "cmarkgfm": version("cmarkgfm"),
            "baseline": BASE, "bound": LIMIT, "inputs": {name: digest(ROOT / name) for name in RECORDED},
            "rss": {}, "installed": {}, "timings": {}}


def measure(data):
    with tempfile.TemporaryDirectory() as tmp:
        cwd = Path(tmp)
        archived = cwd / "base.tar"
        git("archive", "-o", str(archived), BASE)
        baseline = cwd / "base"
        with tarfile.open(archived) as bundle:
            bundle.extractall(baseline, filter="data")
        interpreters = {}
        for mode, line in MUTATIONS.items():
            python, sha = installed(cwd / mode, ROOT, line)
            interpreters[mode] = python
            data["installed"][mode] = sha
            for name, load in EXPECTED:
                if name == mode:
                    rows = []
                    data["rss"][f"{name}/{load}"] = rows
                    samples(python, load, cwd, sha, rows)
        old, _ = installed(cwd / "previous", baseline, None)
        for name, project in (("shelf", baseline / "examples/shelf"), ("roadmap", baseline)):
            data["timings"][name] = measure_time(old, interpreters["intact"], project, cwd)


def interval(load, rows, above, sha):
    if sorted(row["sample"] for row in rows) != [1, 2, 3, 4, 5] or len({row["pid"] for row in rows}) != 5:
        raise ValueError(f"{load}: expected five distinct readings from five processes")
    for row in rows:
        if (row["load"], row["hash"]) != (load, sha):
            raise ValueError(f"{load}: workload or renderer hash mismatch in sample {row['sample']}")
        over = row["bytes"] > LIMIT
        if (row["exit"], row["stderr"]) != (int(over), "current RSS growth exceeded bound" if over else ""):
            raise ValueError(f"{load}: unexpected child result: {row}")
    low, high = min(r["bytes"] for r in rows), max(r["bytes"] for r in rows)
    spread = high - low
    margin = low - LIMIT if above else LIMIT - high
    if above is not None and margin <= spread:
        raise ValueError(f"{load}: RSS margin {margin} <= spread {spread} bytes")
    return low, high, spread, margin if above is not None else "observed only"


def report(data):
    source = (ROOT / RENDER).read_bytes()
    hashes = {mode: hashlib.sha256(variant(source, line)).hexdigest() for mode, line in MUTATIONS.items()}
    if data["bound"] != LIMIT or data["installed"] != hashes or hashes["intact"] != data["inputs"][RENDER]:
        raise ValueError("unexpected RSS bound or renderer hash")
    if set(data["rss"]) != {f"{mode}/{load}" for mode, load in EXPECTED}:
        raise ValueError("unexpected set of RSS conditions")
    lines = ["# Renderer memory", "", f"Calibration commit: `{data['commit']}`",
             f"PR head: `{data['head']}`. Actions run {data['run']}, attempt {data['attempt']}.",
             f"{data['runner']}, Python {data['python']}, cmarkgfm {data['cmarkgfm']}.", "",
             "## RSS margin", "", f"Bound: {LIMIT} bytes. Five processes per condition.", "",
             "| Condition | Minimum bytes | Maximum bytes | Spread bytes | Margin bytes |",
             "|---|---:|---:|---:|---:|"]
    for (mode, load), above in EXPECTED.items():
        name = f"{mode}/{load}"
        stats = interval(load, data["rss"][name], above, data["installed"][mode])
        lines.append("| " + " | ".join(map(str, (name, *stats))) + " |")
    lines.extend(["", "## Check duration", "", "Milliseconds over 20 paired runs, for information.", "",
                  "| Project | Base median | Current median | Base p90 | Current p90 | Median paired difference |",
                  "|---|---:|---:|---:|---:|---:|"])
    for name in ("shelf", "roadmap"):
        base, current = (data["timings"][name][key] for key in ("base", "current"))
        if len(base) != 20 or len(current) != 20:
            raise ValueError(f"{name}: expected 20 pairs")
        stats = (statistics.median(base), statistics.median(current), sorted(base)[17], sorted(current)[17],
                 statistics.median(c - b for c, b in zip(current, base)))
        lines.append(f"| {name} | " + " | ".join(f"{ms:.3f}" for ms in stats) + " |")
    return ("\n".join(lines) + "\n").encode("utf-8")


def verify(raw, summary):
    data = json.loads(raw.read_bytes())
    inputs = data["inputs"]
    if not isinstance(inputs, dict) or sorted(inputs) != sorted(RECORDED):
        raise ValueError(f"the recorded inputs are not {', '.join(RECORDED)}")
    changed = [name for name in COMPARED if inputs[name] != digest(ROOT / name)]
    if changed:
        raise ValueError(f"calibration inputs differ from this tree: {', '.join(changed)}; run the calibration again")
    pin = pinned()
    if pin != data["cmarkgfm"]:
        raise ValueError(f"pyproject.toml pins cmarkgfm {pin}, and the calibration measured {data['cmarkgfm']}; "
                         "run the calibration again")
    if summary.read_bytes() != report(data):
        raise ValueError("report differs from the recorded data")


def run():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("directory", type=Path)
    parser.add_argument("--verify", action="store_true",
                        help="verify the recorded inputs, the cmarkgfm pin, ranges and report offline")
    args = parser.parse_args()
    raw = args.directory / "renderer-memory.json"
    summary = args.directory / "renderer-memory.md"
    if args.verify:
        verify(raw, summary)
    else:
        pin, installed_version = pinned(), version("cmarkgfm")
        if installed_version != pin:
            raise ValueError(f"the installed cmarkgfm {installed_version} is not the pinned {pin}")
        args.directory.mkdir(parents=True, exist_ok=True)
        if raw.exists() or summary.exists():
            raise ValueError("choose an empty output directory for the new run")
        data = metadata()
        try:
            measure(data)
        finally:
            raw.write_bytes((json.dumps(data, indent=2, sort_keys=True) + "\n").encode("utf-8"))
        summary.write_bytes(report(data))
    for file in (raw, summary):
        print(f"{digest(file)}  {file.name}")


if __name__ == "__main__":
    try:
        run()
    except (OSError, ValueError, KeyError, TypeError, subprocess.SubprocessError) as exc:
        sys.exit(f"calibration failed: {exc}")
